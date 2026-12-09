# Tasks: The database stops after a killed run

The feature is one commit, made by the maintainer.

- [x] T001 Run SC-003 with today's code, on a data folder of its own: the database stays running after the second process ends. The output goes to the reviewer.
- [x] T002 Database: take ended pids off the list under the package's lock, once per process and server in `open_engine`, and before the check in `stop_server` (FR-001 to FR-005).
- [x] T003 Fast tests (SC-001), including a test that fails when the package's private lock or list reader is renamed.
- [x] T004 Slow test for a killed process (SC-002 a).
- [x] T005 Closing the terminal: measure what the service does today on Windows (SC-004); find who cleans up on a closed console and on SIGHUP (research, decision 5) and how embedded PostgreSQL packages handle a killed parent (decision 6).
- [x] T006 The hangup handlers for Windows and for Linux and macOS, registered once per process from `cli.main` (FR-006), with their fast tests and the slow test for a closed terminal (SC-002 b).
- [x] T007 `README.md`, `README_tzh.md` (FR-007).
- [x] T008 Checks (ruff, ruff format, mypy, fast suite, `uv lock --check`), line endings.
- [x] T009 Run SC-003 and SC-004 with this feature, on the final code; the outputs go to the reviewer.
- [x] T010 The slow suite, once, in the test container; the maintainer is told in one line before it starts.
- [x] T011 OSV for `uv.lock`; the file list and one commit message.

A fix after the feature, one commit (`contract.json`):

- [x] T012 `chat-bridge` prints the database's address when the service is ready and when it is already running (FR-008, decision 8), with fast tests. The README line waits for the search work's commit, which changes the same README files.
