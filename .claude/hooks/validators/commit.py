"""The writer's git add and git commit after the Owner's "(commit)".

Without a valid permit nothing here lets a call through: a commit stays refused and a git add goes to
the Owner as before. With one, the writer stages only files the work contract covers and commits once,
with one English line under a conventional prefix; the guard reads what is staged before it allows the
commit, and the commit uses the permit. A push is refused for everyone elsewhere."""

from __future__ import annotations

import re
import subprocess

from utils.contract import ContractError, Current, current
from utils.decision import allow_and_log, decide, log
from utils.permit import use, valid
from utils.places import PROJECT_DIR
from utils.roles import ROLES_PATH, Caller
from utils.shell.paths import ShellState
from utils.shell.reading import read_segment
from utils.shell.words import command_segments

ADD_REFUSED = {"-A", "--all", "-u", "--update", ".", "*", ":/", "--force", "-f"}
MESSAGE = re.compile(
    r"^(feat|fix|docs|test|chore|refactor|perf|build|ci|style)(\([\w./-]+\))?!?: [\x20-\x7e]+$"
)
MESSAGE_LIMIT = 100


def deny(caller: Caller, tool_name: str, reason: str) -> None:
    log(caller, tool_name, f"BLOCKED: {reason}")
    decide("deny", reason)


def is_add_or_commit(words: list[str]) -> bool:
    return words[:1] == ["git"] and words[1:2] in (["add"], ["commit"])


def check(caller: Caller, tool_name: str, command: str) -> None:
    if not ROLES_PATH.exists() or not re.search(r"\bgit\b", command):
        return
    if re.search(r"\bgit\b[^|;&\n]*\bpush\b", command):
        return  # refused for everyone by every_role.stop_commits
    segments = command_segments(command)
    if segments is None:
        return  # unreadable: a commit in it is refused by every_role.stop_commits
    found = [words for words in segments if is_add_or_commit(words)]
    if not found:
        return
    if not valid():
        if any(words[1] == "commit" for words in found):
            deny(
                caller,
                tool_name,
                "Only the Owner's own (commit) lets the writer commit.",
            )
        return  # a git add goes to the Owner as before
    try:
        now = current()
    except ContractError as error:
        deny(caller, tool_name, f"The work contract cannot be used: {error}.")
        return
    if now is None:
        deny(
            caller,
            tool_name,
            "No work contract is open, so there is nothing to commit against.",
        )
        return
    # Allowing the command skips every other rule, so with a permit the command holds git add or
    # git commit and nothing else: no other command, no file written, no command substitution.
    if len(found) != len(segments) or "$(" in command or "`" in command:
        deny(
            caller,
            tool_name,
            "With (commit), a command holds only git add or git commit, nothing else.",
        )
    state = ShellState(caller.cwd, {})
    for words in segments:
        read = read_segment(words, state)
        if read is not None and read[2]:
            deny(
                caller,
                tool_name,
                "With (commit), git add and git commit write no file.",
            )
    kinds = {words[1] for words in found}
    if kinds == {"add", "commit"}:
        # The guard reads what is staged before the command runs, so the two run apart.
        deny(caller, tool_name, "Run git add and git commit as two commands.")
    commits = 0
    for words in found:
        if words[1] == "add":
            check_add(caller, tool_name, words[2:], now)
        else:
            commits += 1
            check_commit(caller, tool_name, words[2:], now)
    if commits > 1:
        deny(caller, tool_name, "One commit per (commit).")
    if commits:
        use()
    allow_and_log(caller, tool_name, f"Owner's (commit): {command.strip()[:200]}")


def check_add(
    caller: Caller, tool_name: str, arguments: list[str], now: Current
) -> None:
    paths = [argument for argument in arguments if argument != "--"]
    if not paths:
        deny(caller, tool_name, "git add needs the files, one by one.")
    for argument in paths:
        if argument in ADD_REFUSED or argument.startswith("-"):
            deny(
                caller, tool_name, f"git add {argument} is not allowed; name each file."
            )
        target = (PROJECT_DIR / argument).resolve()
        try:
            name = target.relative_to(PROJECT_DIR).as_posix()
        except ValueError:
            deny(caller, tool_name, f"{argument} is outside the project.")
            return
        if not now.commits(name):
            deny(caller, tool_name, f"{name} is not in {now.contract}.")


def check_commit(
    caller: Caller, tool_name: str, arguments: list[str], now: Current
) -> None:
    # One shape only: git commit -m "<message>". A path would commit the working tree's change of
    # that file past the staged check; -F, -C, --author and the rest change what is committed or how.
    if len(arguments) != 2 or arguments[0] != "-m":
        deny(caller, tool_name, 'Commit as git commit -m "<one line>", nothing else.')
    message = arguments[1]
    if "\n" in message or len(message) > MESSAGE_LIMIT or not MESSAGE.match(message):
        deny(
            caller,
            tool_name,
            "The message is one English line with a conventional prefix, such as 'fix: ...'.",
        )
    staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=20,
        check=False,
    )
    if staged.returncode != 0:
        deny(caller, tool_name, "The guard could not read what is staged.")
    names = [line for line in staged.stdout.splitlines() if line.strip()]
    if not names:
        deny(caller, tool_name, "Nothing is staged.")
    outside = [name for name in names if not now.commits(name)]
    if outside:
        deny(
            caller,
            tool_name,
            f"Staged files outside {now.contract}: {', '.join(outside[:10])}.",
        )
