"""The work contract and the item the work is on.

A piece of work is written as specs/<feature>/contract.json: items, the files each item may change,
and the checks that accept it. .claude/docs/contract_state.json names the contract, the current item
and the contract's SHA-256 when the reviewer opened it. Only the reviewer writes the state, so the
writer cannot move itself to the next item; a contract changed after it was opened no longer matches.

Keys outside the allowed lists are refused by name, as the work order this copies refuses them.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from utils.places import DOCS_DIR, PROJECT_DIR

STATE_PATH = DOCS_DIR / "contract_state.json"
SPECS_PREFIX = "specs/"
CONTRACT_NAME = "contract.json"
TAG = re.compile(r"\[item:\s*([^\]\s]+)\s*\]")

STATE_KEYS = {"contract", "item", "sha256"}
CONTRACT_KEYS = {"items"}
ITEM_KEYS = {"id", "title", "files", "checks"}
CHECK_KEYS = {"run", "expect"}
EXPECT_KEYS = {"exit", "contains"}
# The checks a contract may name: the ones the reviewer may run.
REVIEWER_CHECK = re.compile(
    r"^(uv run --no-sync (pytest|ruff|mypy)( .*)?"
    r"|uv lock --check"
    r"|docker compose -f compose\.test\.yml run --rm( -T)? slow-tests( .*)?)$"
)


class ContractError(Exception):
    """The state or the contract cannot be used; the message says why."""


@dataclass(frozen=True)
class Item:
    id: str
    title: str
    files: tuple[str, ...]
    checks: tuple[tuple[str, int, str | None], ...]


@dataclass(frozen=True)
class Current:
    contract: str
    items: tuple[Item, ...]
    item: Item

    def covers(self, relative_path: str) -> bool:
        return covered(self.item.files, relative_path)

    def covers_any(self, relative_path: str) -> bool:
        return any(covered(item.files, relative_path) for item in self.items)

    def commits(self, relative_path: str) -> bool:
        """Whether a commit may hold the file: any item's file, or the contract itself, which no
        item may list but which goes into the repository with the work."""
        return self.covers_any(relative_path) or same_case(relative_path) == same_case(
            self.contract
        )


def same_case(text: str) -> str:
    # Windows file names ignore case, so a path compares as the file it names.
    return text.casefold() if os.name == "nt" else text


def covered(entries: tuple[str, ...], relative_path: str) -> bool:
    path = same_case(relative_path)
    for entry in entries:
        entry = same_case(entry)
        if path == entry or (entry.endswith("/") and path.startswith(entry)):
            return True
    return False


def relative(path: Path) -> str | None:
    """The project-relative, forward-slash form of a resolved path, or None outside the project."""
    try:
        return path.resolve().relative_to(PROJECT_DIR).as_posix()
    except ValueError:
        return None


def current() -> Current | None:
    """The contract and the item the work is on; None when no state file exists."""
    if not STATE_PATH.exists():
        return None
    state = read_json(STATE_PATH, "the state")
    check_keys(state, STATE_KEYS, "the state", required=STATE_KEYS)
    contract = str(state["contract"])
    parts = PurePosixPath(contract).parts
    if (
        "\\" in contract
        or ".." in parts
        or not contract.startswith(SPECS_PREFIX)
        or PurePosixPath(contract).name != CONTRACT_NAME
    ):
        raise ContractError(
            f"the state names {contract!r}; a contract is specs/<feature>/{CONTRACT_NAME}"
        )
    path = PROJECT_DIR / contract
    if not path.is_file():
        raise ContractError(f"{contract} does not exist")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != str(state["sha256"]).lower():
        raise ContractError(
            f"{contract} changed after the reviewer opened it (SHA-256 now {digest[:12]}...)"
        )
    items = read_items(read_json(path, contract), contract)
    wanted = str(state["item"])
    for item in items:
        if item.id == wanted:
            return Current(contract, items, item)
    raise ContractError(f"the state's item {wanted!r} is not in {contract}")


def read_json(path: Path, name: str) -> dict[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise ContractError(f"{name} cannot be read: {error}") from error
    if not isinstance(value, dict):
        raise ContractError(f"{name} is not a JSON object")
    return value


def check_keys(
    value: dict[str, object], allowed: set[str], name: str, required: set[str]
) -> None:
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise ContractError(
            f"{name} has keys that are not allowed: {', '.join(unknown)}"
        )
    missing = sorted(required - set(value))
    if missing:
        raise ContractError(f"{name} lacks {', '.join(missing)}")


def read_items(contract: dict[str, object], name: str) -> tuple[Item, ...]:
    check_keys(contract, CONTRACT_KEYS, name, required=CONTRACT_KEYS)
    raw_items = contract["items"]
    if not isinstance(raw_items, list) or not raw_items:
        raise ContractError(f"{name}: items is not a non-empty list")
    items: list[Item] = []
    for index, raw in enumerate(raw_items, start=1):
        where = f"{name} item {index}"
        if not isinstance(raw, dict):
            raise ContractError(f"{where} is not an object")
        check_keys(raw, ITEM_KEYS, where, required=ITEM_KEYS)
        item_id = raw["id"]
        if not isinstance(item_id, str) or not re.fullmatch(
            r"[A-Za-z0-9._-]+", item_id
        ):
            raise ContractError(f"{where}: id is not letters, digits, '.', '_' or '-'")
        if any(item.id == item_id for item in items):
            raise ContractError(f"{where}: id {item_id!r} is used twice")
        items.append(
            Item(
                item_id,
                str(raw["title"]),
                read_files(raw["files"], where, name),
                read_checks(raw["checks"], where),
            )
        )
    return tuple(items)


def read_files(raw: object, where: str, contract: str) -> tuple[str, ...]:
    if not isinstance(raw, list) or not raw:
        raise ContractError(f"{where}: files is not a non-empty list")
    files: list[str] = []
    for entry in raw:
        if not isinstance(entry, str) or not entry:
            raise ContractError(f"{where}: a files entry is not a non-empty string")
        posix = PurePosixPath(entry)
        if (
            "\\" in entry
            or posix.is_absolute()
            or re.match(r"^[A-Za-z]:", entry)
            or ".." in posix.parts
        ):
            raise ContractError(
                f"{where}: {entry!r} is not a relative, forward-slash path without .."
            )
        if covered((entry,), contract):
            raise ContractError(f"{where}: {entry!r} covers the contract itself")
        files.append(entry)
    return tuple(files)


def read_checks(raw: object, where: str) -> tuple[tuple[str, int, str | None], ...]:
    if not isinstance(raw, list) or not raw:
        raise ContractError(f"{where}: checks is not a non-empty list")
    checks: list[tuple[str, int, str | None]] = []
    for check in raw:
        if not isinstance(check, dict):
            raise ContractError(f"{where}: a check is not an object")
        check_keys(check, CHECK_KEYS, f"{where} check", required=CHECK_KEYS)
        run = check["run"]
        if not isinstance(run, str) or not REVIEWER_CHECK.match(run):
            raise ContractError(f"{where}: {run!r} is not a check the reviewer may run")
        expect = check["expect"]
        if not isinstance(expect, dict):
            raise ContractError(f"{where}: expect is not an object")
        check_keys(expect, EXPECT_KEYS, f"{where} expect", required={"exit"})
        if expect["exit"] != 0:
            raise ContractError(f"{where}: expect exit is not 0")
        contains = expect.get("contains")
        if contains is not None and not isinstance(contains, str):
            raise ContractError(f"{where}: expect contains is not a string")
        checks.append((run, 0, contains))
    return tuple(checks)


def briefing(now: Current) -> str:
    """What the session is told each turn and after a compaction."""
    lines = [
        f"Work contract: {now.contract}. Current item [item: {now.item.id}] {now.item.title}.",
        "Files this item may change: " + ", ".join(now.item.files) + ".",
        "Checks that accept it:",
        *(
            f"- {run} (exit 0{f', output contains {contains!r}' if contains else ''})"
            for run, _, contains in now.item.checks
        ),
        f"Open every message to the other session and every reply with [item: {now.item.id}].",
    ]
    return "\n".join(lines)
