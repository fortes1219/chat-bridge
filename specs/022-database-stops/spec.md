# Feature Specification: The database stops after a killed run

**Feature Branch**: `022-database-stops` (feature directory; no git branch is tied to it)

**Created**: 2026-12-02

**Status**: Draft

**Input**: User description: "The embedded database does not stop on its own after a hard stop."

## Why

The embedded server package, pixeltable-pgserver 0.7.2, keeps the processes that use a server in a
list on disk, `pgdata/.handle_pids.json`. A process adds its pid when it starts or joins the server
and takes it off as it leaves; the process that leaves the list empty stops the server
(`postgres_server.py:326-331`). Nothing checks whether a listed process still runs
(`utils.py:258-289`).

A process that never leaves, because it was killed, crashed or had its window closed, keeps its pid
on the list for good. From then on, every process that leaves finds another pid there and leaves
the server running, so the server never stops again. On the machine this was found on, the list
held one pid whose process had ended, and a server started on 2026-11-25 was still running on
2026-12-02.

Closing the terminal window or tab is one of those ways, not a clean stop. On Windows, the process
gets up to five seconds to clean up, but Python cannot use them: the service ended 0.05 seconds
after its console was closed, with no shutdown run. On Linux and macOS, a closed terminal sends
SIGHUP, which ends a Python process at once unless something handles it, and nothing does
(research, decision 5).

The latest release, 0.7.2, and the package's main branch behave the same, and so does the project
it was forked from. Pixeltable, the package's main user, never stops the server at all (research,
decision 1).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - After a killed run, the next normal run stops the database (Priority: P1)

**Acceptance Scenarios**:

1. **Given** the service was killed (`taskkill /F`, `kill -9`) while the database ran, **When** the service is started again and stopped with Ctrl+C, **Then** the database stops.
2. **Given** the same, **When** a command such as `chat-bridge ingest <folder>` runs and ends normally, **Then** the database stops.
3. **Given** a database left running by an earlier killed run, with that run's pid still on the list, **When** `uv run chat-bridge` is started and stopped with Ctrl+C, **Then** the database stops, with no other step.
4. **Given** two chat-bridge processes use the database, **When** one ends normally, **Then** the database keeps running for the other; **When** the second ends too, **Then** it stops, as today.
5. **Given** a listed pid whose process still runs, **When** a process starts, joins or leaves, **Then** that pid stays on the list.

### User Story 2 - Closing the terminal stops the database (Priority: P1)

**Acceptance Scenarios**:

1. **Given** the service runs in a console window or terminal tab on Windows, **When** the window or tab is closed, **Then** the database stops before the process ends.
2. **Given** the service runs in a terminal on Linux or macOS, **When** the terminal is closed, **Then** the database stops before the process ends.
3. **Given** another chat-bridge process still uses the database, **When** the first one's terminal is closed, **Then** the database keeps running, as in User Story 1, scenario 4.
4. **Given** the service runs, **When** Ctrl+C or Ctrl+Break is pressed, **Then** it stops as today: the service's own shutdown runs and stops the database.
5. **Given** the service was started on Linux or macOS with `nohup`, **When** its terminal is closed, **Then** it keeps running, as before this feature.

## Requirements *(mandatory)*

- **FR-001**: The first time a process starts or joins the embedded database, the pids on the database's list whose process no longer runs are taken off the list, before the process uses the database. This is done once per process and database, not on every request.
- **FR-002**: When the service stops the database as it shuts down, the same is done first; then the package's own check for the last process runs, unchanged.
- **FR-003**: A pid is taken off only when no process has it. A pid that a running process has stays, whatever that process is; the process's own pid always stays.
- **FR-004**: The list is read and changed under the lock the package takes around it, so a process that starts or leaves at the same time is neither lost nor counted twice.
- **FR-005**: Nothing else about the database changes: where it keeps its data, how it starts, how it stops.
- **FR-006**: When a chat-bridge command's terminal goes away, it stops the database as the service's shutdown does (FR-002), before the process ends: on Windows from the console's close event, then the process ends as Windows ends it; on Linux and macOS from SIGHUP, then the process ends as SIGHUP's default ends it. Every other console event and signal, Ctrl+C and Ctrl+Break among them, is left as it is. A SIGHUP that was set to be ignored when the process started, as `nohup` sets it, stays ignored. The handler is registered once per process, from the main thread, when a command starts.
- **FR-007**: The README in both languages says what happens to the database on Ctrl+C, on closing the terminal, and on a forced end.
- **FR-008**: `chat-bridge` prints where the database is, so a database client can connect: once the service is ready, next to the chat page's address, and when it finds the service already running. The line gives the connection string, the port, the user and that there is no password, and says the port changes each time the database starts. The address is read from the database's own `postmaster.pid`; nothing is printed when there is none.

## Not done

- A forced end, such as `taskkill /F`, `kill -9` or a crash, runs no code of the process, so the
  database is not stopped then. It stops when the next run ends
  normally. The embedded PostgreSQL packages checked for other languages do the same, and none
  stops the server when the process that started it is killed (research, decision 6).
- A command that ends normally (ingest, collect, truth, search) takes ended pids off when it
  starts, not when it ends; a process killed while such a command runs is taken off by the next
  run.
- When the operating system has given an ended process's pid to another running program, that pid
  counts as running, and the database runs until that program ends too. This errs toward not
  stopping a database something may still use.
- Closing the terminal cuts off an answer being written; that question is not recorded, as before
  this feature. Only the database is stopped; the service's own shutdown does not run.
- No automated test closes a console on Windows: the fast tests cover the handler and its
  registration, and the closes were measured by hand (research, Runs). On Linux, a slow test
  closes a terminal.
- The package is not changed, copied or patched.

## Success Criteria *(mandatory)*

- **SC-001**: Fast tests: ended pids are taken off, running pids and the process's own stay; the list is changed under the package's lock; stopping the service takes ended pids off before the package's check; opening the database twice takes them off once; the hangup handler is registered once per process with `stop_server`; the console handler runs the cleanup on a closed console, leaves Ctrl+C and Ctrl+Break alone, and still reports a failed cleanup as handled; the SIGHUP handler runs the cleanup and then ends the process with SIGHUP's default; a SIGHUP found ignored is left ignored.
- **SC-002**: Slow tests in the test container (Linux), on a real embedded database: (a) a child process opens the database and is killed with `SIGKILL`; the test then opens the database and stops it as the service does; the database's process is no longer running. (b) a child process that watches for a hangup as `chat-bridge` does runs in a terminal of its own and opens the database; the terminal is closed; the child ends by SIGHUP, the database's process is no longer running, and the list is empty.
- **SC-003**: Windows, on a data folder of its own, no model and no service: a child process opens the database and is killed with `taskkill /F`; a second process opens the database and ends normally; the database's process is gone. Run once with today's code, where it stays, and once with this feature.
- **SC-004**: Windows, in a pseudo console, which is how Windows Terminal and VS Code's terminal host a shell, closed under a running process. (a) `uv run chat-bridge --no-browser` itself, once, on an existing data folder and the downloaded model: after the console closes, the database is no longer running and the list is empty. (b) A stand-in, the service's app under uvicorn without the page, prices or model, on a data folder of its own: before this feature the database stays running; with it, it stops and the list is empty. (c) A handler that blocks for two seconds runs to its end when started through the `.venv` Python, `uv run` and an entry-point launcher uv made.
