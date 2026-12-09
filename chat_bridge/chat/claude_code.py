"""Runs the user's own logged-in Claude Code as an answering model that can only write text.

Each answer is one new `claude -p` process:
- every built-in tool and MCP server is off, and no session is saved, so whatever a question or
  a document talks the model into, it can only write text;
- the system prompt comes from a file, and the sources and the question come in on standard
  input, so the command line holds no text from the user or the documents;
- the child signs in with the local Claude Code login only: the key variables are taken out of
  its environment, so a key in the user's shell is never billed.

The answer streams: Claude Code writes one JSON message per line, partial messages included,
and each text piece is passed on as it arrives, so the user reads the answer while it is written.
"""

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from asyncio.subprocess import Process
from collections.abc import AsyncIterator, Callable, Sequence
from pathlib import Path
from typing import Any

from chat_bridge.chat.programs import (
    Effort,
    Login,
    LoginStatus,
    ModelChoice,
    ProgramError,
    Usage,
    UsageCallback,
    end_process_tree,
    token_count,
)

# A question that names no model runs on Opus, the runtime default the model configuration page
# gives for Pro, Max, Ultra, Team and Enterprise accounts, named so nothing else picks it. The
# page's `default` alias is not offered: on an account whose own setting was Fable, a run with
# `--model default` still ran Fable and failed for want of usage credits.
DEFAULT_MODEL = "opus"
# The aliases the same page lists for `--model`. `best` is `opus` again, `opusplan` differs only in
# plan mode, and the 1M-context variants bill to credits on some plans, so they are left out.
MODELS = (
    ModelChoice(DEFAULT_MODEL, "Opus"),
    ModelChoice("sonnet", "Sonnet"),
    ModelChoice("haiku", "Haiku"),
    ModelChoice("fable", "Fable"),
)

# Nothing from the user's own Claude Code setup (settings, hooks, MCP servers), no built-in
# tools, and no session saved to disk. With no tools the model can only write text, and the
# user's setup cannot give it any.
SETUP_ARGS = ("--restricted", "--strict-mcp-config")
NO_TOOLS = ("--tools", "")
SESSION_ARGS = ("--no-session-persistence",)
ISOLATION_ARGS = (*SETUP_ARGS, *NO_TOOLS, *SESSION_ARGS)
# Web search and web reading, the only tools a search of the web is given.
WEB_TOOLS = "WebSearch,WebFetch"
# One JSON message per line, partial messages included, so pieces of the answer can be passed
# on before the answer ends.
STREAM_ARGS = (
    "--output-format",
    "stream-json",
    "--verbose",
    "--include-partial-messages",
)
# One JSON result at the end, holding a reply in the shape the schema after these gives.
SHAPED_ARGS = ("--output-format", "json", "--json-schema")
# With one of these set, `claude -p` would use a key instead of the user's login, and bill an
# account the user may not know is set.
STRIPPED_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL")
# Claude Code takes this before `--effort` (model-config, "Adjust effort level"); `--restricted`
# keeps the user's settings out, and this keeps the user's shell from setting the level instead.
SETUP_ENV = ("CLAUDE_CODE_EFFORT_LEVEL",)
# The native installer's folder: "~/.local/bin/claude on macOS/Linux or
# %USERPROFILE%\.local\bin\claude.exe on Windows" (Claude Code's install troubleshooting page).
# The installer adds it to the user's PATH, but a service started before the install keeps the
# PATH it started with, so "check again" would not find it there.
INSTALL_DIR = Path.home() / ".local" / "bin"
# Reading the login calls no model. A status that takes longer than this means Claude Code is
# stuck, and the question is better refused than left waiting.
LOGIN_STATUS_TIMEOUT_SECONDS = 15
# One answer reads eight whole sections and may write at length. A shorter limit would cut off
# answers that are slow but working; past this, a stuck run is stopped so it cannot hold the
# request forever.
ANSWER_TIMEOUT_SECONDS = 600
# On Windows the child gets no console window of its own, so no window opens while answering.
CREATION_FLAGS = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
# How much of Claude Code's error output an error message quotes.
ERROR_TAIL_CHARS = 300
# The longest output line read. A line holds one message, and the final result holds the whole
# answer; asyncio's default of 64 KB could cut a long answer, so lines up to 1 MB are read.
MAX_LINE_BYTES = 1024 * 1024
# A result's per-model counts, for every model call of the run (the Agent SDK reference,
# `ModelUsage`). The input count leaves out what was read from and written to the cache, which the
# two other counts hold, so all three make the input.
INPUT_COUNTS = ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")
OUTPUT_COUNT = "outputTokens"


__all__ = [
    "DEFAULT_MODEL",
    "ClaudeCodeError",
    "Login",
    "LoginStatus",
    "login_status",
    "models",
    "reply_in_shape",
    "stream_answer",
    "web_reply_in_shape",
]


class ClaudeCodeError(ProgramError):
    """Claude Code could not be run, or it reported an error. The message says which."""


def child_env() -> dict[str, str]:
    """This process's environment without the key variables and the effort variable."""
    left_out = {*STRIPPED_ENV, *SETUP_ENV}
    return {name: value for name, value in os.environ.items() if name not in left_out}


def effort_args(effort: Effort | None) -> tuple[str, ...]:
    """The level a run is started at; none leaves the model's own default."""
    return () if effort is None else ("--effort", effort.value)


def model_args(model: str | None) -> tuple[str, ...]:
    """The model a run is started on. A chat question always names one, `DEFAULT_MODEL` when the
    user chose none: without `--model`, Claude Code takes the model the user set for their own
    Claude Code, which may bill to usage credits. None, as `collect` and `truth` run, adds
    nothing."""
    return () if model is None else ("--model", model)


async def models() -> list[ModelChoice]:
    return list(MODELS)


def find_executable() -> str:
    """The `claude` executable: on PATH first, then in the native installer's folder, under the
    name the system gives it (`claude.exe` on Windows)."""
    found = shutil.which("claude") or shutil.which("claude", path=str(INSTALL_DIR))
    if found is None:
        raise ClaudeCodeError("Claude Code is not installed")
    return found


async def _start(args: list[str], *, with_input: bool) -> Process:
    return await asyncio.create_subprocess_exec(
        *args,
        stdin=asyncio.subprocess.PIPE if with_input else asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=child_env(),
        creationflags=CREATION_FLAGS,
        limit=MAX_LINE_BYTES,
    )


async def _stop(process: Process) -> None:
    """End Claude Code and every process it started (programs.end_process_tree).

    An npm install is a `.cmd` launcher in front of node; ending only the launcher left Claude
    Code writing the answer after the person stopped it.
    """
    problem = await end_process_tree(process)
    if problem is not None:
        raise ClaudeCodeError(f"Claude Code {problem}")


async def login_status() -> LoginStatus:
    """The local login as an answer sees it. Never raises.

    It runs with the same environment as an answer, so a key that an answer would not use
    does not count as a login.
    """
    try:
        executable = find_executable()
    except ClaudeCodeError as error:
        return LoginStatus(Login.NOT_INSTALLED, str(error))
    try:
        process = await _start([executable, "auth", "status"], with_input=False)
    except OSError as error:
        return LoginStatus(Login.UNKNOWN, f"Claude Code could not be started: {error}")
    try:
        output, _ = await asyncio.wait_for(
            process.communicate(), LOGIN_STATUS_TIMEOUT_SECONDS
        )
    except TimeoutError:
        detail = "`claude auth status` did not reply in time"
        try:
            await _stop(process)
        except ClaudeCodeError as error:
            detail = f"{detail}, and {error}"
        return LoginStatus(Login.UNKNOWN, detail)
    return login_from_status(output)


def login_from_status(output: bytes) -> LoginStatus:
    """Read the JSON `claude auth status` prints. Only `"loggedIn": true` counts as logged in."""
    try:
        payload = json.loads(output)
    except ValueError:
        return LoginStatus(Login.UNKNOWN, "the login status is not JSON")
    if not isinstance(payload, dict):
        return LoginStatus(Login.UNKNOWN, "the login status is not a JSON object")
    state = Login.LOGGED_IN if payload.get("loggedIn") is True else Login.NOT_LOGGED_IN
    return LoginStatus(state, str(payload.get("authMethod") or "none"))


def _text_piece(message: dict[str, Any]) -> str | None:
    """The text a partial message adds, if any. It holds one raw API stream event."""
    if message.get("type") != "stream_event":
        return None
    event = message.get("event")
    if not isinstance(event, dict) or event.get("type") != "content_block_delta":
        return None
    delta = event.get("delta")
    if not isinstance(delta, dict) or delta.get("type") != "text_delta":
        return None
    text = delta.get("text")
    return text if isinstance(text, str) else None


def usage_of(result: dict[str, Any] | None) -> Usage | None:
    """The run's tokens from its result's `modelUsage`, summed over the models; None when there is
    none or a count is not a whole number."""
    models = result.get("modelUsage") if result else None
    if not isinstance(models, dict) or not models:
        return None
    inputs = cached = outputs = 0
    for entry in models.values():
        if not isinstance(entry, dict):
            return None
        fresh, read, written, out = (
            token_count(entry.get(name)) for name in (*INPUT_COUNTS, OUTPUT_COUNT)
        )
        if fresh is None or read is None or written is None or out is None:
            return None
        inputs += fresh + read + written
        cached += read
        outputs += out
    return Usage(inputs, cached, outputs)


def _report_usage(
    result: dict[str, Any] | None, on_usage: UsageCallback | None
) -> None:
    usage = usage_of(result)
    if on_usage is not None and usage is not None:
        on_usage(usage)


def _failure(
    result: dict[str, Any] | None, exit_code: int | None, stderr: str
) -> str | None:
    """Why the run failed, or None when it succeeded.

    Each of the three can happen without the others: Claude Code can exit 0 and still report an
    error in its result, or stop before it writes a result at all.
    """
    tail = stderr.strip()[-ERROR_TAIL_CHARS:]
    if result is None:
        return f"Claude Code ended without a result (exit code {exit_code}): {tail}"
    if result.get("is_error") is True:
        return f"Claude Code reported an error: {str(result.get('result'))[:ERROR_TAIL_CHARS]}"
    if exit_code != 0:
        return f"Claude Code exited with code {exit_code}: {tail}"
    return None


def web_tool_args(sites: Sequence[str]) -> tuple[str, ...]:
    """Web search, and web reading only on `sites` and their subdomains.

    `--tools` limits which tools there are; `--allowedTools` lets them run without a prompt, which
    a `-p` run otherwise denies. A web reading rule matches its host only, so each site has a rule
    for its subdomains too (Claude Code's permissions documentation).
    """
    rules = [
        rule
        for site in sites
        for rule in (f"WebFetch(domain:{site})", f"WebFetch(domain:*.{site})")
    ]
    return ("--tools", WEB_TOOLS, "--allowedTools", ",".join(["WebSearch", *rules]))


def shaped_command_line(
    executable: str,
    schema: dict[str, Any],
    prompt_file: str,
    tool_args: Sequence[str],
    effort: Effort | None = None,
    model: str | None = None,
) -> list[str]:
    """How Claude Code is started for a reply in the given shape, with the given tools."""
    return [
        executable,
        "-p",
        *SETUP_ARGS,
        *tool_args,
        *SESSION_ARGS,
        *model_args(model),
        *effort_args(effort),
        *SHAPED_ARGS,
        json.dumps(schema, separators=(",", ":")),
        "--system-prompt-file",
        prompt_file,
    ]


async def reply_in_shape(
    system_prompt: str,
    input_text: str,
    schema: dict[str, Any],
    *,
    on_start: Callable[[list[str]], None],
    effort: Effort | None = None,
    model: str | None = None,
    on_usage: UsageCallback | None = None,
) -> dict[str, Any]:
    """Run Claude Code once, with no tools, for a reply in the given JSON shape, and return it.
    Raises ClaudeCodeError when the run fails or ends without a reply in that shape."""
    return await _reply_in_shape(
        system_prompt, input_text, schema, NO_TOOLS, on_start, effort, model, on_usage
    )


async def web_reply_in_shape(
    system_prompt: str,
    input_text: str,
    schema: dict[str, Any],
    sites: Sequence[str],
    *,
    on_start: Callable[[list[str]], None],
) -> dict[str, Any]:
    """Run Claude Code once, with web search and with web reading on `sites`, for a reply in the
    given JSON shape. Raises ClaudeCodeError as `reply_in_shape` does."""
    return await _reply_in_shape(
        system_prompt, input_text, schema, web_tool_args(sites), on_start
    )


async def _reply_in_shape(
    system_prompt: str,
    input_text: str,
    schema: dict[str, Any],
    tool_args: Sequence[str],
    on_start: Callable[[list[str]], None],
    effort: Effort | None = None,
    model: str | None = None,
    on_usage: UsageCallback | None = None,
) -> dict[str, Any]:
    """The schema is fixed text, so it may be on the command line; the input goes on standard
    input."""
    with tempfile.TemporaryDirectory(prefix="chat-bridge-") as folder:
        prompt_file = Path(folder) / "system_prompt.md"
        prompt_file.write_text(system_prompt, encoding="utf-8")
        args = shaped_command_line(
            find_executable(), schema, str(prompt_file), tool_args, effort, model
        )
        on_start(args)
        process = await _start(args, with_input=True)
        try:
            output, stderr = await process.communicate(input_text.encode("utf-8"))
        finally:
            await _stop(process)
    # A run that failed may still have used tokens; its result says how many.
    _report_usage(parsed_result(output), on_usage)
    return shaped_reply(
        output, process.returncode, stderr.decode("utf-8", errors="replace")
    )


def parsed_result(output: bytes) -> dict[str, Any] | None:
    """The JSON result `--output-format json` prints, or None when it printed none."""
    try:
        result = json.loads(output)
    except ValueError:
        return None
    return result if isinstance(result, dict) else None


def shaped_reply(output: bytes, exit_code: int | None, stderr: str) -> dict[str, Any]:
    """The reply in the asked-for shape from the JSON result `--output-format json` prints."""
    result = parsed_result(output)
    failure = _failure(result, exit_code, stderr)
    if failure:
        raise ClaudeCodeError(failure)
    # A run that ends without valid structured output, for example because the model declined,
    # has no such field (headless.md, "Get structured output").
    reply = result.get("structured_output") if result else None
    if not isinstance(reply, dict):
        raise ClaudeCodeError(
            "Claude Code ended without a reply in the asked-for shape"
        )
    return reply


async def stream_answer(
    system_prompt: str,
    input_text: str,
    *,
    on_start: Callable[[list[str]], None],
    effort: Effort | None = None,
    model: str | None = None,
    on_usage: UsageCallback | None = None,
) -> AsyncIterator[str]:
    """Yield the answer's text pieces as Claude Code writes them.

    `on_start` gets the command line just before the process starts, so the caller can keep it
    as evidence of how the model ran. When no partial message comes through, the whole answer
    from the final result is yielded once instead. Raises ClaudeCodeError when Claude Code
    fails or runs past the time limit.
    """
    with tempfile.TemporaryDirectory(prefix="chat-bridge-") as folder:
        prompt_file = Path(folder) / "system_prompt.md"
        prompt_file.write_text(system_prompt, encoding="utf-8")
        args = [
            find_executable(),
            "-p",
            *ISOLATION_ARGS,
            *model_args(model),
            *effort_args(effort),
            *STREAM_ARGS,
            "--system-prompt-file",
            str(prompt_file),
        ]
        on_start(args)
        process = await _start(args, with_input=True)
        try:
            async for piece in _read_answer(process, input_text, on_usage):
                yield piece
        finally:
            await _stop(process)


async def _read_answer(
    process: Process, input_text: str, on_usage: UsageCallback | None = None
) -> AsyncIterator[str]:
    if process.stdin is None or process.stdout is None or process.stderr is None:
        raise ClaudeCodeError("Claude Code started without its pipes")
    try:
        process.stdin.write(input_text.encode("utf-8"))
        await process.stdin.drain()
        process.stdin.close()
    except (BrokenPipeError, ConnectionResetError):
        pass  # The child ended early; its output and exit code below say why.
    # Read the error output alongside, so a full pipe cannot stall the child.
    stderr_task = asyncio.create_task(process.stderr.read())

    deadline = asyncio.get_running_loop().time() + ANSWER_TIMEOUT_SECONDS
    result: dict[str, Any] | None = None
    streamed = False
    while True:
        remaining = deadline - asyncio.get_running_loop().time()
        try:
            line = await asyncio.wait_for(process.stdout.readline(), max(remaining, 0))
        except TimeoutError:
            stderr_task.cancel()
            raise ClaudeCodeError(
                f"Claude Code did not finish within {ANSWER_TIMEOUT_SECONDS} seconds"
            ) from None
        if not line:
            break
        try:
            message = json.loads(line)
        except ValueError:
            continue  # Not a message; the result line decides success.
        if not isinstance(message, dict):
            continue
        piece = _text_piece(message)
        if piece:
            streamed = True
            yield piece
        if message.get("type") == "result":
            result = message

    exit_code = await process.wait()
    stderr = (await stderr_task).decode("utf-8", errors="replace")
    _report_usage(result, on_usage)
    failure = _failure(result, exit_code, stderr)
    if failure:
        raise ClaudeCodeError(failure)
    final_text = result.get("result") if result else None
    if not streamed and isinstance(final_text, str):
        yield final_text
