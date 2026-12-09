# Guard

Claude Code runs `guard.py` before every Bash, PowerShell, Edit, Write, NotebookEdit, SendMessage
and Workflow call (`.claude/settings.json`). It answers deny, ask (the person at the keyboard gets a
prompt) or allow, or says nothing and leaves the call to the normal permission flow. If the guard
itself fails to run, the call is blocked (`"onFailure": "block"`, Claude Code 2.1.295 or later), not
let through. The hook runs `python`, so a `python` command must be on the PATH; on a machine with
only `python3`, every Bash and file call is blocked until the command in `.claude/settings.json` is
changed.

The same entry also runs on four more events, which keep the work on its contract. They never block
on an error, because a failing prompt hook would lock the maintainer out:

| Event | What it does |
|---|---|
| `UserPromptSubmit` | Puts the current contract item, its files and its checks in front of the session; turns the maintainer's own `(commit)` into a one-time permit |
| `Stop` | Stops a reply that does not open with `[item: <current item>]` or is not written in Chinese, once |
| `SessionStart` | After a compaction, puts the current item back |
| `PreCompact` | Tells the compaction summary to keep the current item |

## The work contract

A piece of work is `specs/<feature>/contract.json`: items, the files each item may change, and the
checks that accept it (commands the reviewer may run, exit 0, optionally an expected line of output).
`.claude/docs/contract_state.json` (kept on this machine) names the contract, the current item and
the contract's SHA-256. Only the reviewer writes the state: it runs the item's checks, logs the
result and moves the state to the next item. A contract changed after it was opened no longer
matches its hash.

```json
{ "items": [ { "id": "3", "title": "Search ranks by BM25", "files": ["chat_bridge/search/"],
               "checks": [ { "run": "uv run --no-sync pytest tests/search", "expect": { "exit": 0 } } ] } ] }
```

## What it stops

| Rule | Answer |
|---|---|
| `git push` | deny, for every session |
| `git commit` | deny, unless the writer holds the maintainer's permit (below) |
| The writer editing a project file outside `specs/`, `.specify/` and `.claude/docs/` that the current contract item does not list, by file tool or by shell; or any such edit while no contract is open or the contract does not match its state | deny |
| A message between sessions whose first line does not name the current item, while a contract is open | deny |
| Writing the state (the writer) or the commit permit (every session), by file tool or naming it in a command | deny |
| With the permit: `git add` of a file outside the contract or with `-A`, `-u`, `.`; `git commit` with `-a`, `--amend`, `--no-verify`, a staged file outside the contract, more than one line, or a message without a conventional prefix; `git add` and `git commit` in one command | deny |
| Installing or removing packages; `git add`, `checkout`, `reset`, `stash` and other changes to the repository state | ask |
| Changing the guard, its role list or the settings that load it | ask (writer), deny (reviewer) |
| Editing a repository file while the feature in progress has no spec, plan and tasks, has an open `[NEEDS CLARIFICATION]`, or has no complete Packages table in `research.md` (a need without an installable package, a GPL or AGPL license, a citation without commit and line) | deny, by file tool or by shell |
| Writing outside the project, the session's scratch folder and this project's memory (another project's memory included), by file tool or by shell | ask |
| Deleting a folder outside the scratch folder | ask |
| Sending data to another machine: `curl -d`, `-F`, `-T`, `-X POST` (glued forms such as `-XPOST` included), `wget --post-*`, `Invoke-RestMethod -Body`, `gh` commands that create or change something, `scp`, `rsync` or `sftp` to a remote host, `ssh`; this machine's own services and the OSV vulnerability lookups are not asked about | ask |
| The reviewer changing any project file outside `.claude/docs/`, running the project, a model CLI or an installer, or changing a repository | deny |
| Reading `.env` files and the Claude Code and Codex login files | deny, by the `permissions.deny` rules in `.claude/settings.json` |

Every shell command (its first line and how many lines follow; a heredoc's body is not kept),
every message between sessions, every edit of a repository file or of a file under `.claude/`, and
every refusal and prompt is written to `.claude/guard.log` (kept on this machine).

## The commit permit

The maintainer writes `(commit)` in a prompt, in either session. The prompt hook then writes
`.claude/docs/commit_permit.json`; it lasts 30 minutes or one commit. The prompt hook also fires on a
message another session sends, a background task's report and a scheduled task, and its input does
not say who wrote the prompt, so a prompt carrying any of their markers gives no permit, and pasted
text is taken out first. A prompt that says `(commit)` but does not count is logged, and the session
is told to say so. `git push` stays the maintainer's.

- The permit is used when the guard allows the commit, before git runs; if git then fails, the
  maintainer says `(commit)` again.
- Commit before the reviewer closes the state after the last item: with no contract open, a commit is
  refused.
- With the permit, a command holds only `git add <files>` or `git commit -m "<one line>"`, and the two
  run as separate commands.

## What it does not stop

- Whether a change inside a file the contract item lists serves that item; the reviewer reviews the
  diff. Traditional and Simplified Chinese are not told apart.
- A script the shell runs could write the state or the permit file; only commands that name them are
  refused.
- Shell commands are read, not run. A program that reads or writes files by itself, such as a
  Python script started from the shell, is not seen; neither is a command whose text the guard
  cannot parse, which is only logged.
- Reading files is not checked, except for the paths the deny rules name, and the deny rules
  cover Claude's file tools and the file commands Claude Code recognizes, not scripts.
- Native Windows has no sandbox for Claude Code, so none of this is an operating-system boundary.

## Roles

`roles.json` lists the session ids of the writer and the reviewer:

```json
{ "writer": ["<session id>"], "reviewer": ["<session id>"] }
```

It is private, so a clone has none. Without it every session is the writer: code still waits for
its spec, and commits, installs, writes outside the project and uploads still stop. The cost: if
the file goes missing on a machine that has a reviewer, the reviewer's limits are gone without a
warning. A session that is in neither list gets the reviewer's limits as ask instead of deny.

## Tests

```
uv run --no-sync pytest .claude/hooks/tests
```

Each module builds a throwaway project with this guard installed and asks the guard about calls
the way Claude Code does. Cases name places with tokens (`<project>`, `<scratch>`, `<home>`) and
sessions by role, so they hold no machine's paths and no real session ids.

## Layout

```
hooks
│
├── guard.py                  entry: reads the call, finds who is calling, hands the call on
├── roles.json                session ids of the writer and the reviewer (private)
│
├── validators                the rules, one module per use
│   ├── every_role.py         logging every command; commits, installs, repository changes, uploads
│   ├── contract.py           edits and messages against the current contract item
│   ├── commit.py             git add and git commit after the maintainer's (commit)
│   ├── reply.py              Stop: the reply opens with the item and is in Chinese
│   ├── prompt.py             UserPromptSubmit, SessionStart, PreCompact: the item in front of the session
│   ├── self_protection.py    the guard's own files and the settings that load it
│   ├── spec_gate.py          code waits for its spec, plan, tasks and Packages table
│   ├── writer.py             the writer's file and shell rules
│   ├── messages.py           messages between sessions are logged
│   └── reviewer              the reviewer's limits (also for a session in neither list)
│       ├── files.py          file tools: internal documents, scratch folder, memory only
│       ├── shell.py          shell: one simple command at a time
│       ├── commands.py       which commands it may run, and the checks
│       ├── git.py            git that reads; changes only in the scratch folder
│       ├── targets.py        where its shell may write, and what it may run
│       └── refusal.py        deny for the reviewer, ask for an unlisted session
│
├── tests                     one module per use, run against a throwaway project
│   ├── conftest.py           the throwaway project, and asking the guard about one call
│   ├── test_reviewer.py      the reviewer's limits
│   ├── test_writer.py        the writer's rules and the spec gate
│   ├── test_every_role.py    sending data out; every shell command is logged
│   ├── test_roles.py         a session in neither list, subagents, a clone without the list
│   ├── test_contract.py      the work contract: edits, messages, the state and the permit
│   ├── test_reply.py         the reply check and the prompt-side hooks, broken inputs included
│   └── test_commit.py        the maintainer's (commit)
│
└── utils                     what every rule shares
    ├── roles.py              who is calling
    ├── contract.py           the contract, the state and the current item
    ├── permit.py             the commit permit
    ├── calls.py              the file or command a call names
    ├── decision.py           the answer to Claude Code, and the log
    ├── places.py             the folders the guard knows
    └── shell                 reading a shell command without running it
        ├── words.py          split into simple commands; arguments
        ├── paths.py          variables and cd, to the path a word names
        ├── writes.py         which paths a command writes
        └── reading.py        one simple command: name, words, paths written
```
