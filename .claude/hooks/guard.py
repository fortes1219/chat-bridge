"""The guard for the chat-bridge sessions: one entry for every Claude Code hook event it is set on.

PreToolUse: Claude Code passes the tool call as JSON on stdin and the decision is made by code, not
by the model:

  deny  -> the call is refused
  ask   -> the Owner gets a permission prompt showing the call
  allow -> the call goes through without a prompt and is written to the log
  (no output) -> the normal permission flow applies

Stop, UserPromptSubmit, SessionStart and PreCompact keep the work on its contract: the reply opens
with the current item, and the current item is put in front of the session. These never block on an
error: a failing prompt hook would lock the Owner out.

This file only reads the call, finds who is calling and hands the call to the rules for it. The rules
are in validators/, what they share in utils/; README.md draws the tree.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NoReturn

# Read before anything can fail, so a broken import still knows which event it is answering.
RAW = sys.stdin.buffer.read()
TOOL_EVENT = "PreToolUse"


def event_of(raw: bytes) -> str:
    try:
        return str(json.loads(raw.decode("utf-8")).get("hook_event_name") or TOOL_EVENT)
    except Exception:
        return TOOL_EVENT


def ask_by_hand(reason: str) -> NoReturn:
    """The answer when the guard itself is broken. It needs nothing from the package, so a module
    that fails to load still turns into a prompt on a tool call, never into a silent pass; on the
    other events it lets the Owner's prompt and the reply through."""
    if event_of(RAW) != TOOL_EVENT:
        sys.stderr.write(f"[chat-bridge guard] {reason}\n")
        sys.exit(0)
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": TOOL_EVENT,
                "permissionDecision": "ask",
                "permissionDecisionReason": f"[chat-bridge guard] {reason}",
            }
        },
        sys.stdout,
    )
    sys.exit(0)


# The package sits next to this file. Python puts this folder on the import path only when it is not
# started isolated (-I) or with PYTHONSAFEPATH, so it is put there by name.
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    # Shared: what the guard reads from a call, what it answers, where, and who is calling
    from utils.calls import file_path, shell_command
    from utils.decision import decide, log
    from utils.places import PROJECT_DIR
    from utils.roles import WRITER, Caller, session_role

    # Rules, one module per use
    from validators import (
        commit,
        contract,
        every_role,
        messages,
        prompt,
        reply,
        reviewer,
        writer,
    )
except Exception as error:  # a module that cannot load must not turn into a silent pass
    ask_by_hand(
        f"Guard could not load ({type(error).__name__}: {error}); check it by hand."
    )

ToolCheck = Callable[[Caller, str, dict[str, object]], None]
EventCheck = Callable[[Caller, dict[str, object]], None]


def check_message(
    caller: Caller, tool_name: str, tool_input: dict[str, object]
) -> None:
    contract.check_message(caller, tool_name, str(tool_input.get("message") or ""))
    messages.log_message(caller, tool_name, tool_input)


def check_workflow(
    caller: Caller, tool_name: str, tool_input: dict[str, object]
) -> None:
    if caller.role != WRITER:
        reviewer.refuse_workflow(caller, tool_name)


def check_file(caller: Caller, tool_name: str, tool_input: dict[str, object]) -> None:
    path = file_path(tool_input)
    contract.protect_file(caller, tool_name, path)
    rules = writer if caller.role == WRITER else reviewer
    rules.check_file(caller, tool_name, path)


def check_shell(caller: Caller, tool_name: str, tool_input: dict[str, object]) -> None:
    command = shell_command(tool_input)
    every_role.record(caller, tool_name, command)
    contract.protect_command(caller, tool_name, command)
    if caller.role == WRITER:
        commit.check(caller, tool_name, command)
    every_role.stop_commits(command)
    rules = writer if caller.role == WRITER else reviewer
    rules.check_shell(caller, tool_name, command)
    every_role.ask_before_uploads(caller, tool_name, command)


# Tools not listed here are left to the normal permission flow.
TOOL_CHECKS: dict[str, ToolCheck] = {
    "SendMessage": check_message,
    # Workflow agents edit code and run the project, and the documentation does not say whether
    # hooks see their tool calls.
    "Workflow": check_workflow,
    "Edit": check_file,
    "Write": check_file,
    "NotebookEdit": check_file,
    "Bash": check_shell,
    "PowerShell": check_shell,
}
EVENT_CHECKS: dict[str, EventCheck] = {
    "Stop": reply.check,
    "UserPromptSubmit": prompt.on_prompt,
    "SessionStart": prompt.on_session_start,
    "PreCompact": prompt.on_pre_compact,
}


def caller_of(call: dict[str, object]) -> Caller:
    return Caller(
        session_role(call),
        str(call.get("session_id") or ""),
        Path(str(call.get("cwd") or PROJECT_DIR)).resolve(),
    )


def main() -> None:
    # Claude Code sends UTF-8. On Windows, text-mode stdin would decode it with the console code
    # page and fail on any non-ASCII character, so the bytes are decoded here.
    call = json.loads(RAW.decode("utf-8"))
    event = str(call.get("hook_event_name") or TOOL_EVENT)
    if event != TOOL_EVENT:
        check_event(event, call)
        return
    tool_name = str(call.get("tool_name") or "")
    check = TOOL_CHECKS.get(tool_name)
    if check is not None:
        check(caller_of(call), tool_name, call.get("tool_input") or {})


def check_event(event: str, call: dict[str, object]) -> None:
    """Any error is logged and let through: these events must not lock the Owner out."""
    try:
        caller = caller_of(call)
        rule = EVENT_CHECKS.get(event)
        if rule is not None:
            rule(caller, call)
    except SystemExit:
        raise
    except Exception as error:
        try:
            log(
                caller_of(call),
                event,
                f"ERROR let through: {type(error).__name__}: {error}",
            )
        except Exception:
            sys.stderr.write(f"[chat-bridge guard] {event}: {error}\n")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:  # a broken guard must not turn into a silent pass
        if event_of(RAW) != TOOL_EVENT:
            sys.exit(0)
        decide(
            "ask",
            f"Guard could not read this call ({type(error).__name__}); check it by hand.",
        )
