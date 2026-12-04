# Implementation Plan: Work follows a contract the guard checks

## Summary

The guard that already checks shell, file and message calls also reads a contract and a state file.
Four more Claude Code hook events call the same entry, `guard.py`, which hands each event to its
module. Everything uses the Python standard library.

## Technical Context

- Python 3.13, standard library only (json, hashlib, pathlib, datetime).
- Claude Code hook events: PreToolUse (already used), Stop, UserPromptSubmit, PreCompact,
  SessionStart.
- The role of a session comes from `.claude/hooks/roles.json`, as today.

## Files

| File | Change |
|---|---|
| `.claude/hooks/guard.py` | Reads `hook_event_name` and hands Stop, UserPromptSubmit, PreCompact and SessionStart to their modules; PreToolUse as today |
| `.claude/hooks/utils/contract.py` | New: read the state and the contract, check keys and the hash, give the current item and its text for the session |
| `.claude/hooks/utils/permit.py` | New: write, read and use the commit permit |
| `.claude/hooks/validators/contract.py` | New: writer file edits and messages between sessions against the current item |
| `.claude/hooks/validators/reply.py` | New: the Stop check of the last reply |
| `.claude/hooks/validators/prompt.py` | New: UserPromptSubmit, SessionStart and PreCompact output; the permit from the maintainer's prompt |
| `.claude/hooks/validators/writer.py` | `git add` and `git commit` with a valid permit; the state and permit files refused |
| `.claude/hooks/validators/every_role.py` | Tool writes to the permit file refused for every role; `git push` refused |
| `.claude/settings.json` | The four new hook events, each calling `guard.py` |
| `.claude/hooks/tests/test_contract.py`, `test_reply.py`, `test_permit.py` | New cases, one per scenario |
| `.claude/hooks/README.md`, `.claude/CLAUDE.md` | What the guard now checks; who may commit and when |

## Order

1. Contract and state reading, with the file and message checks and their tests.
2. Stop, UserPromptSubmit, SessionStart and PreCompact output, with tests.
3. The commit permit, with tests.
4. Settings and README; installed only after the maintainer approves the settings change in the
   writer's session.
