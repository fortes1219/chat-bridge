"""The work contract's rules for tool calls: the writer changes only the current item's files,
messages between sessions name the current item, and nobody's tools touch the state or the permit.

Only on a machine with a role list (utils.roles), as the other limits."""

from __future__ import annotations

import re
from pathlib import Path

from utils.contract import STATE_PATH, TAG, ContractError, Current, current, relative
from utils.decision import decide, log
from utils.permit import PERMIT_PATH
from utils.places import DOCS_DIR, is_inside
from utils.roles import ROLES_PATH, WRITER, Caller

from validators.spec_gate import SPECIFY_DIR, SPECS_DIR

# Folders the writer edits without a contract: where the contract itself is written, and notes.
FREE_DIRS = (SPECS_DIR, SPECIFY_DIR, DOCS_DIR)
STATE_IN_COMMAND = re.compile(r"contract_state\.json", re.IGNORECASE)
PERMIT_IN_COMMAND = re.compile(r"commit_permit\.json", re.IGNORECASE)


def applies() -> bool:
    return ROLES_PATH.exists()


def deny(caller: Caller, tool_name: str, reason: str) -> None:
    log(caller, tool_name, f"BLOCKED: {reason}")
    decide("deny", reason)


def protect_file(caller: Caller, tool_name: str, path: Path) -> None:
    """The permit is written only by the prompt hook; the state only by the reviewer."""
    if not applies():
        return
    if is_inside(path, PERMIT_PATH):
        deny(
            caller,
            tool_name,
            "The commit permit is written only from the Owner's own prompt.",
        )
    if caller.role == WRITER and is_inside(path, STATE_PATH):
        deny(caller, tool_name, "Only the reviewer moves the work contract's state.")


def protect_command(caller: Caller, tool_name: str, command: str) -> None:
    if not applies():
        return
    if PERMIT_IN_COMMAND.search(command):
        deny(caller, tool_name, "The command names the commit permit.")
    if caller.role == WRITER and STATE_IN_COMMAND.search(command):
        deny(caller, tool_name, "The command names the work contract's state.")


def check_edit(caller: Caller, tool_name: str, path: Path) -> None:
    """A writer edit of a project file outside specs/, .specify/ and .claude/docs/ needs a valid
    contract whose current item covers the file."""
    if not applies() or caller.role != WRITER:
        return
    if any(is_inside(path, folder) for folder in FREE_DIRS):
        return
    target = relative(path)
    if target is None:
        return
    now = state_or_refusal(caller, tool_name)
    if not now.covers(target):
        deny(
            caller,
            tool_name,
            f"{target} is not in item {now.item.id} of {now.contract}. "
            f"Item {now.item.id} may change: {', '.join(now.item.files)}.",
        )


def state_or_refusal(caller: Caller, tool_name: str) -> Current:
    try:
        now = current()
    except ContractError as error:
        deny(caller, tool_name, f"The work contract cannot be used: {error}.")
        raise
    if now is None:
        deny(
            caller,
            tool_name,
            "No work contract is open. Write it as specs/<feature>/contract.json and ask the "
            "reviewer to open it.",
        )
        raise AssertionError("unreachable")
    return now


def check_message(caller: Caller, tool_name: str, message: str) -> None:
    """With a valid state, the first line names the current item; otherwise it is not checked, so
    the two sessions can still agree on how to fix the contract."""
    if not applies():
        return
    try:
        now = current()
    except ContractError:
        return
    if now is None:
        return
    first = message.strip().splitlines()[:1]
    tags = TAG.findall(first[0]) if first else []
    if now.item.id not in tags:
        deny(
            caller,
            tool_name,
            f"The first line must name the current item: [item: {now.item.id}].",
        )
