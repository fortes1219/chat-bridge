# Feature Specification: Work follows a contract the guard checks

**Feature Branch**: `dev/rc-0.2.0`
**Created**: 2026-12-05
**Status**: Draft

Each piece of work is written as a contract: numbered items, the files each item may change, and the
checks that accept it. The guard reads the contract and the current item, and refuses what is outside
it. The writer cannot move to the next item; the reviewer moves it after the item's checks pass.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edits outside the current item are refused (Priority: P1)

1. **Given** a sealed contract whose current item lists `chat_bridge/search/`, **When** the writer
   edits `chat_bridge/ingest/service.py` with a file tool or a shell write the guard reads, **Then**
   the edit is refused and the message names the current item and the files it may change.
2. **Given** the same contract, **When** the writer edits `chat_bridge/search/service.py`, **Then**
   the edit goes through.
3. **Given** the contract file was changed after the reviewer recorded its hash, or holds a key that
   is not allowed, **When** the writer edits a project file, **Then** the edit is refused and the
   reason is named.
4. **Given** no state file on a machine with a role list, **When** the writer edits a project file
   outside `specs/`, `.specify/` and `.claude/docs/`, **Then** the edit is refused: the contract is
   written under `specs/` and the reviewer opens it first.
5. **Given** a path written with `..`, backslashes, another letter case or as an absolute path,
   **When** it is checked, **Then** it is compared as the file it names.

### User Story 2 - Messages between sessions carry the current item (Priority: P1)

1. **Given** a valid state at item `3`, **When** either session sends a message whose first line does
   not contain `[item: 3]`, **Then** the message is refused.
2. **Given** the reviewer moves the state to item `4`, **When** it then sends `[item: 4]`, **Then**
   the message goes through.
3. **Given** a broken state or contract, **When** a session sends a message, **Then** it goes through,
   so the two sessions can agree on the fix.

### User Story 3 - A reply to the maintainer opens with the item and is in Chinese (Priority: P1)

1. **Given** a valid state at item `3`, **When** a reply ends whose first line lacks `[item: 3]`,
   **Then** the reply is stopped and the session rewrites it.
2. **Given** any state, **When** a reply ends whose text outside code has fewer Han characters than
   Latin letters, or whose first sentence after the tag has no Han character, **Then** it is stopped.
   An English reply with one Han character is stopped; a Chinese reply with paths and commands in
   backticks, or with a commit message in a code block, goes through.
3. **Given** the rewrite is itself checked (`stop_hook_active`), **When** it still fails, **Then** it
   goes through and is logged.

### User Story 4 - The current item is in front of the session every turn (Priority: P1)

1. **Given** a valid state, **When** a prompt is submitted, **Then** the session receives the current
   item, its files and its checks before it works.
2. **Given** a compaction, **When** it runs, **Then** the summary is told to keep the current item and
   the contract path, and after it the current item is put back in front of the session.
3. **Given** any error in these hooks (a broken state, an unreadable contract, an unknown event),
   **When** it happens, **Then** it is logged and the prompt, the reply or the compaction goes on.

### User Story 5 - A commit happens only on the maintainer's own "(commit)" (Priority: P1)

1. **Given** the maintainer types a prompt containing `(commit)` in either session, **When** the writer runs `git add` with the item's files and then
   `git commit -m "<one line>"`, **Then** they go through once; the commit uses the permit.
2. **Given** `(commit)` appears in a prompt that also carries a message from another session, a
   background task report or a system reminder, or only inside a pasted block, **When** the writer
   runs `git commit`, **Then** it is refused.
3. **Given** a permit older than 30 minutes or already used, **When** the
   writer runs `git commit`, **Then** it is refused.
4. **Given** a valid permit, **When** the writer stages a file outside the contract, uses `git add -A`,
   `-u` or `.`, or commits with `-a`, `--amend`, `--no-verify` or a message that is not one English
   line with a conventional prefix, **Then** it is refused.
5. **Given** any permit, **When** any session runs `git push`, **Then** it is refused.

## Requirements *(mandatory)*

- **FR-001**: The contract is `contract.json` in a feature's folder under `specs/`. Allowed keys:
  `items`; per item `id`, `title`, `files`, `checks`; per check `run`, `expect`; per expect `exit`
  (must be 0) and `contains`. A `run` is one of the commands the reviewer may run (`uv run --no-sync`
  pytest, ruff or mypy; `uv lock --check`; the documented container command). `files` entries are
  relative, forward-slash paths without `..`; an entry ending in `/` is a folder. No entry may cover
  the contract itself.
- **FR-002**: The state is `.claude/docs/contract_state.json` with `contract` (a path under `specs/`),
  `item` and `sha256` (the contract file's SHA-256). The writer's tools, and shell
  commands that name it, are refused; the reviewer writes it.
- **FR-003**: On a machine with a role list, a writer edit of a project file outside `specs/`,
  `.specify/` and `.claude/docs/`, by a file tool or by a shell write the guard reads, goes through only
  when the state and the contract are valid and the path is under one of the current item's `files`.
- **FR-004**: With a valid state, a message between sessions goes through only when its first line
  contains `[item: <current item>]`; with no state or a broken one it is not checked.
- **FR-005**: The Stop hook checks `last_assistant_message`: with a valid state its first line
  contains `[item: <current item>]`; always, outside code blocks and backticks Han characters are not
  fewer than Latin letters, and the first sentence after the tag has a Han character. A failing reply
  is stopped; when `stop_hook_active` is set it goes through and is logged.
- **FR-006**: The UserPromptSubmit hook and the SessionStart hook print the current item, its files and
  its checks; the PreCompact hook prints that the summary must keep them. These hooks start no other
  program, and on any error they log and exit 0. They are installed without `onFailure: "block"`; the
  PreToolUse hook keeps it.
- **FR-007**: The UserPromptSubmit hook writes `.claude/docs/commit_permit.json` (time, session) when
  the prompt, with pasted blocks removed, contains `(commit)` and carries no cross-session message,
  task notification or system reminder. Tools and shell commands of every session that name the permit
  are refused.
- **FR-008**: `git add` and `git commit` by the writer go through only with a permit younger than 30
  minutes and not yet used; `git add` names only paths covered by the contract;
  at `git commit` the guard reads the staged files (`git diff --cached --name-only`) and refuses any
  outside the contract; the commit marks the permit used. `git push` is refused for every session.
- **FR-009**: The reviewer may run `uv run --no-sync pytest .claude/hooks/tests`.
- **FR-010**: Every decision is written to `.claude/guard.log` as today.

## Success Criteria *(mandatory)*

- **SC-001**: One guard test case per scenario above, in `.claude/hooks/tests/`, all passing.
- **SC-002**: Each hook triggered once by hand in the real sessions: an edit outside the item refused, a
  message with the wrong item refused, an English reply stopped, the item present after `/compact`,
  `(commit)` typed by the maintainer over Remote Control allowing one commit, and a relayed
  `(commit)` not.

## Not done

- The checks run by `run` are not started by the guard; the reviewer runs them, compares with
  `expect`, logs the result in the work's graph and then moves the state.
- Whether the change inside an allowed file serves the item is not judged by code; the reviewer reviews
  the diff.
- Traditional and Simplified Chinese are not told apart.
- Files written by a program the shell runs are not seen, and a script could forge the permit file;
  the README says so.
- A machine without `.claude/hooks/roles.json` gets none of these checks.
