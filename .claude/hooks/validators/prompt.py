"""Hooks that put the current item in front of the session: on each prompt, after a compaction,
and in the compaction summary. The prompt hook also turns the Owner's "(commit)" into a permit.

Only on a machine with a role list, as the other limits. These hooks start no other program, and any
error is logged and let through: a failing prompt hook would block the Owner's prompt, and he may be
on a phone."""

from __future__ import annotations

import json
import sys

from utils.contract import ContractError, briefing, current
from utils.decision import log
from utils.permit import PERMIT_MINUTES, commit_request, grant
from utils.roles import ROLES_PATH, Caller


def current_text() -> str | None:
    try:
        now = current()
    except ContractError as error:
        return f"The work contract cannot be used: {error}. Ask the reviewer to fix the state."
    return briefing(now) if now is not None else None


def add_context(event: str, text: str) -> None:
    json.dump(
        {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}},
        sys.stdout,
    )


def on_prompt(caller: Caller, call: dict[str, object]) -> None:
    if not ROLES_PATH.exists():
        return
    notes: list[str] = []
    granted, marker = commit_request(str(call.get("prompt") or ""))
    if granted:
        grant(caller.session)
        log(caller, "UserPromptSubmit", "commit permit granted from the Owner's prompt")
        notes.append(
            f"The Owner wrote (commit): one commit is allowed within {PERMIT_MINUTES} minutes."
        )
    elif marker is not None:
        log(
            caller,
            "UserPromptSubmit",
            f"(commit) seen but not counted: the prompt carries {marker}",
        )
        notes.append(
            f"This prompt says (commit), but it was not counted because it carries {marker}. "
            "Tell the Owner in your reply, so he can say it again in a prompt of his own."
        )
    text = current_text()
    if text is not None:
        notes.append(text)
    if notes:
        add_context("UserPromptSubmit", "\n".join(notes))


def on_session_start(caller: Caller, call: dict[str, object]) -> None:
    if not ROLES_PATH.exists():
        return
    text = current_text()
    if text is not None:
        add_context("SessionStart", text)


def on_pre_compact(caller: Caller, call: dict[str, object]) -> None:
    if not ROLES_PATH.exists():
        return
    text = current_text()
    if text is not None:
        # PreCompact's plain stdout is the instruction for the compaction summary. Written as UTF-8
        # bytes: on Windows the text stream would use the console code page.
        sys.stdout.buffer.write(
            (
                "Keep in the summary, word for word, the work contract and the current item:\n"
                + text
            ).encode("utf-8")
        )
