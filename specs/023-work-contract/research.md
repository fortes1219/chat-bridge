# Research: Work follows a contract the guard checks

## Packages

No package is added. The hooks are Claude Code's own; the code uses the Python standard library.
`python/cpython@0d4bd512fc42` is the commit of the tag v3.13.18.

| Need | Package | Version | License | Size | Dependency declared in | Called in |
|---|---|---|---|---|---|---|
| Check the last reply before a turn ends | Claude Code Stop hook | Claude Code 2.1.295 or later | Anthropic Commercial Terms | none: part of Claude Code | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/settings.json:58` | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/hooks/stop.py:170` |
| Put the current item in front of the session on each prompt, and read the prompt for `(commit)` | Claude Code UserPromptSubmit hook | Claude Code 2.1.295 or later | Anthropic Commercial Terms | none: part of Claude Code | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/settings.json:80` | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/hooks/user_prompt_submit.py:159` |
| Tell the compaction summary what to keep | Claude Code PreCompact hook | Claude Code 2.1.295 or later | Anthropic Commercial Terms | none: part of Claude Code | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/settings.json:90` | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/hooks/pre_compact.py:112` |
| Put the current item back after compaction | Claude Code SessionStart hook | Claude Code 2.1.295 or later | Anthropic Commercial Terms | none: part of Claude Code | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/settings.json:101` | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/hooks/session_start.py:172` |
| Hash the contract file | hashlib, Python standard library | 3.13.18 | PSF-2.0 | none: part of Python | `python/cpython@0d4bd512fc42:Lib/hashlib.py:58` | `pixeltable/pixeltable-pgserver@36dc59dcbbc3:src/pixeltable_pgserver/utils.py:325` |
| Read the contract, the state and the hook input | json, Python standard library | 3.13.18 | PSF-2.0 | none: part of Python | `python/cpython@0d4bd512fc42:Lib/json/__init__.py:304` | `disler/claude-code-hooks-mastery@052ad1cbd5ae:.claude/hooks/user_prompt_submit.py:155` |

## Advisories

None: nothing is installed.

## Decisions

1. **The contract is data, checked by code.** A piece of work is written as items, each with the files
   it may change and the checks that accept it; keys outside an allowed list are refused, and the file
   is hashed so a change after review is caught. This is the shape of the maintainer's earlier
   work-order tool, which seals a work order and checks it again before work starts.
2. **Only the reviewer moves the state.** The writer cannot write the state file, so it cannot accept
   its own work. The reviewer runs the item's checks, compares them with `expect`, logs the result and
   then moves the state.
3. **One entry for every hook event.** `guard.py` already finds the caller's role; the new events go
   through it so the role and the log stay in one place.
4. **The tag is ASCII**, `[item: <id>]`, so the public files stay English.
5. **A rewrite at most once.** The Stop hook reads `stop_hook_active`, as the example above does, and
   lets the second attempt through with a log line, so a turn cannot loop.
6. **The commit permit.** The hooks reference (code.claude.com/docs/en/hooks.md, "UserPromptSubmit")
   says the hook also fires on a scheduled task, a background subagent's report and a message another
   session sends, and its input has no field saying who wrote the prompt; pasted text arrives between
   `<pasted_content id="…">` lines. So a prompt that carries any of those markers gives no permit, and
   pasted blocks are removed before looking for `(commit)`. How a prompt sent over Remote Control
   arrives is tried first in SC-002. The permit lasts 30 minutes or one commit, whichever comes first;
   the 30 minutes is our choice, no precedent. `git push` stays refused. The maintainer's own `(commit)` is enough;
   the reviewer's review is advice to him, not a lock. A `(commit)` he writes while describing the rule
   also gives a permit; that risk is accepted.
8. **The new hooks fail open.** The same reference says that with `onFailure: "block"` a
   UserPromptSubmit failure blocks the prompt, that a stuck UserPromptSubmit hook stalls the session
   (default timeout 30 seconds), and that PreCompact's exit 2 blocks compaction. The maintainer may be
   on a phone, so these hooks log their errors and exit 0; only PreToolUse blocks on failure.
7. **Han, not Traditional.** Telling Traditional from Simplified needs a converter; the check asks only
   for a Han character after the tag.
