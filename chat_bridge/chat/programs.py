"""What the two answering programs share: their names, their login states, their errors, and how
they are stopped.

Each program is a module with the same five functions, `login_status()`, `models()`,
`reply_in_shape()`, `web_reply_in_shape()` and `stream_answer()`, and a `DEFAULT_MODEL`, so the
service picks one from a table and nothing else changes with the program. A chat question passes
the level it is answered at and its model; without a level, a program runs at its model's own
default, and a question that names no model runs on the program's `DEFAULT_MODEL`. A run that
reports its tokens hands them to `on_usage`.
"""

import asyncio
from asyncio.subprocess import Process
from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol

import psutil

# How long a stopped program, and every process it started, may take to end.
STOP_TIMEOUT_SECONDS = 10


class Program(StrEnum):
    CLAUDE_CODE = "claude-code"
    CODEX = "codex"


class Effort(StrEnum):
    """How hard the model thinks: the three levels the page offers, named as both programs name
    them (Claude Code's `--effort`, Codex's `model_reasoning_effort`)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# A question that names no level is answered at this one.
DEFAULT_EFFORT = Effort.MEDIUM


@dataclass(frozen=True)
class ModelChoice:
    """A model a program offers: the id it is started with and the name the page shows."""

    id: str
    name: str


@dataclass(frozen=True)
class Usage:
    """One run's tokens as its program reported them. `input_tokens` is all of the input, the part
    read from the cache included; `cached_input_tokens` is that part."""

    input_tokens: int
    cached_input_tokens: int
    output_tokens: int


# Called once a run has ended, with the tokens it reported.
UsageCallback = Callable[[Usage], None]


def token_count(value: object) -> int | None:
    """A reported count: a whole number of zero or more, else None, never a guess."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


class Login(StrEnum):
    LOGGED_IN = "logged in"
    NOT_LOGGED_IN = "not logged in"
    NOT_INSTALLED = "not installed"
    # The status could not be read. It is never taken for a login.
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class LoginStatus:
    state: Login
    # How the program says it is signed in, or why the state is unknown. Kept for errors and
    # logs, never sent to the client: a program's own status text can name the account.
    detail: str


class ProgramError(Exception):
    """An answering program could not be run, or it reported an error. The message says which."""


class UnknownModelError(ProgramError):
    """A question named a model its program does not offer. Raised before the program runs."""

    def __init__(self, model: str, offered: Sequence[ModelChoice]) -> None:
        ids = ", ".join(choice.id for choice in offered)
        super().__init__(f"the model '{model}' is not offered; choose one of: {ids}")


def chosen_model(model: str, offered: Sequence[ModelChoice]) -> str:
    """The model a question names, when it is one of `offered`."""
    if not any(choice.id == model for choice in offered):
        raise UnknownModelError(model, offered)
    return model


async def end_process_tree(process: Process) -> str | None:
    """End a program and every process it started; why that failed, or None when all ended.

    On Windows npm installs Claude Code and Codex behind a `.cmd` launcher that starts node, which
    starts the program. Killing the launcher alone would leave the program answering, on the
    user's plan, and holding the output pipes: the pipes never reach their end, so they are left
    for the garbage collector, which after the service has ended prints "I/O operation on closed
    pipe". The processes below it are listed before the kill, because a killed parent no longer
    leads to them. Every kill is sent before the first wait, so a stop that a cancelled request
    interrupts has still ended them all.
    """
    if process.returncode is not None:
        return None
    try:
        below = psutil.Process(process.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        below = []
    process.kill()
    for child in below:
        # One that cannot be killed is left for the check below, which reports it.
        with suppress(psutil.NoSuchProcess, psutil.AccessDenied):
            child.kill()
    _, alive = await asyncio.to_thread(
        psutil.wait_procs, below, timeout=STOP_TIMEOUT_SECONDS
    )
    if alive:
        pids = ", ".join(str(child.pid) for child in alive)
        return f"left processes running after the stop: {pids}"
    try:
        await asyncio.wait_for(process.wait(), STOP_TIMEOUT_SECONDS)
    except TimeoutError:
        return f"did not stop within {STOP_TIMEOUT_SECONDS} seconds"
    return None


class AnsweringProgram(Protocol):
    """What the service needs from a program's module."""

    # The model a question that names none runs on, the first `models()` lists.
    DEFAULT_MODEL: str

    async def login_status(self) -> LoginStatus: ...

    async def models(self) -> list[ModelChoice]: ...

    async def reply_in_shape(
        self,
        system_prompt: str,
        input_text: str,
        schema: dict[str, Any],
        *,
        on_start: Callable[[list[str]], None],
        effort: Effort | None = None,
        model: str | None = None,
        on_usage: UsageCallback | None = None,
    ) -> dict[str, Any]: ...

    async def web_reply_in_shape(
        self,
        system_prompt: str,
        input_text: str,
        schema: dict[str, Any],
        sites: Sequence[str],
        *,
        on_start: Callable[[list[str]], None],
    ) -> dict[str, Any]: ...

    def stream_answer(
        self,
        system_prompt: str,
        input_text: str,
        *,
        on_start: Callable[[list[str]], None],
        effort: Effort | None = None,
        model: str | None = None,
        on_usage: UsageCallback | None = None,
    ) -> AsyncIterator[str]: ...
