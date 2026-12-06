# Research: The database stops after a killed run

Sources were opened on 2026-12-02. A citation `owner/repo@commit:path:line` points at the file as it
was at that commit. `pixeltable/pixeltable-pgserver@36dc59dcbbc3` is the head of its main branch,
2026-10-30; release 0.7.2 followed on 2026-11-03, and the installed 0.7.2 has the same lines.

## Packages

| Need | Package | Version | License | Size | Dependency declared in | Called in |
|---|---|---|---|---|---|---|
| The list of processes using the embedded database, the lock around it, and stopping the database when the last process leaves (decisions 1, 2) | pixeltable-pgserver | 0.7.2 | Apache-2.0 | none added: already a dependency | `pixeltable/pixeltable@385726c17d75:pyproject.toml:70` | `pixeltable/pixeltable@385726c17d75:pixeltable/env.py:673` |
| Tell whether a listed process still runs (decision 2) | psutil | 7.2.2 | BSD-3-Clause | none added: already a dependency (spec 004) | `pixeltable/pixeltable-pgserver@36dc59dcbbc3:pyproject.toml:34` | `pixeltable/pixeltable-pgserver@36dc59dcbbc3:src/pixeltable_pgserver/utils.py:197-199` |
| Register a handler for the console's close event on Windows (decision 5) | ctypes, Python standard library | 3.13.18 | PSF-2.0 | none added: part of Python | `python/cpython@0d4bd512fc42:Lib/test/win_console_handler.py:11-13` | `python/cpython@0d4bd512fc42:Lib/test/win_console_handler.py:18`, `:33-39` |
| Stop on SIGHUP, a closed terminal on Linux and macOS (decision 5) | signal, Python standard library | 3.13.18 | PSF-2.0 | none added: part of Python | `gorakhargosh/watchdog@33885d1615f8:src/watchdog/watchmedo.py:742` | `gorakhargosh/watchdog@33885d1615f8:src/watchdog/watchmedo.py:752-766` |

No package is added. `python/cpython@0d4bd512fc42` is the commit of the tag v3.13.18.

## Advisories

No package or runtime is added or changed. OSV, queried 2026-12-02: pixeltable-pgserver 0.7.2 and
psutil 7.2.2 have no advisories; the 158 package versions in `uv.lock`, sent the same day, have
none either. The page's lock is not touched by this feature.

## Decisions

### 1. The database still stops when the last process leaves

- **Decision**: Keep the package's default, which stops the database when the last process using
  it leaves, and make that work after a killed run.
- **Rationale**: chat-bridge has stopped the database this way since its first feature, so no
  server is left running between runs (`chat_bridge/database.py`, `open_engine`). The problem is
  that after a killed run it never stops again.
- **Alternatives considered**: Never stop the database, as pixeltable does: it passes
  `cleanup_mode=None` (`pixeltable/pixeltable@385726c17d75:pixeltable/env.py:673`), so its server
  keeps running after every run. That leaves a server running after every run, which is the
  opposite of what is asked. No newer release fixes the list: 0.7.2 is the latest on PyPI, the
  main branch's `_cleanup` is the same
  (`pixeltable/pixeltable-pgserver@36dc59dcbbc3:src/pixeltable_pgserver/postgres_server.py:326-331`),
  and so is the forked project's (`orm011/pgserver@3b227607a6c9:src/pgserver/postgres_server.py:203-208`).
  The package's pull request 25, "Start reliably after a crash or container teardown" (merged
  2026-10-29, in 0.7.2), handles a stale `postmaster.pid`, not this list. Its issue tracker has no
  issues; no pull request is about this list's ended pids.

### 2. A pid no process has is taken off the list

- **Decision**: Before a process uses the database, and before the service's shutdown check, the
  pids on the list that no running process has are taken off, under the package's lock.
- **Rationale**: A pid with no process behind it is stale. The same package treats its other pid
  file that way: a `postmaster.pid` whose pid no live server holds is removed
  (`pixeltable/pixeltable-pgserver@36dc59dcbbc3:src/pixeltable_pgserver/postgres_server.py:232-239`).
  Gunicorn treats its pid file the same way: no process with that pid means the file is stale
  (`benoitc/gunicorn@5ced50eedef4:gunicorn/pidfile.py:64-86`). Whether a pid runs is asked of
  psutil, the call the package makes for it (`process_is_running`,
  `pixeltable/pixeltable-pgserver@36dc59dcbbc3:src/pixeltable_pgserver/utils.py:197-199`).
- **The package's names used**: `global_process_id_list` and its `get_and_remove` are public. The
  lock, `PostgresServer._lock`, and the list's reader, `DiskList._get`, are private: the package
  has no public way to read the list under its lock. The lock is a class attribute, and the
  package's own `upgrade_db` takes it from outside an instance
  (`pixeltable/pixeltable-pgserver@36dc59dcbbc3:src/pixeltable_pgserver/postgres_server.py:451`).
  The version is pinned (`==0.7.2`), and a fast test fails when either name changes.
- **Alternatives considered**: Keeping a list of our own next to the package's: a second copy of
  what the package already keeps. Changing or copying the package's code: not done (constitution,
  principle I). Taking pids off without the lock: a process that starts at the same moment could
  be lost from the list, and the database would then be stopped under it.

### 3. Where it is done

- **Decision**: In `open_engine`, the first time a process uses a given server (once per server,
  through `functools.cache`), and in `stop_server`, before the package's check.
- **Rationale**: Every command and the service open the database through `open_engine`, so a pid
  left by a killed run is taken off by whatever runs next. `open_engine` runs for every request,
  several times a question, so the list is read once per process and server instead: each read
  takes the package's lock across processes. A command ends through the package's own exit hook,
  which then finds only running processes. The service ends by raising its stop signal again,
  which runs no exit hook (`chat_bridge/chat/server.py`, `lifespan`), so it stops the database in
  `stop_server`; a command killed while the service ran is taken off there.
- **Alternatives considered**: An exit hook of our own for the short commands: it would also catch
  a process killed while a short command runs, at the cost of a second exit path; that process is
  taken off by the next run instead (spec, Not done).

### 4. A pid reused by another program counts as running

- **Decision**: A listed pid that some running process has stays on the list, whatever program it
  is.
- **Rationale**: The processes on the list are any Python program that opened the database: the
  service, its commands, tests. They have no fixed name to compare. Keeping the pid errs toward
  not stopping a database something may still use; the next run takes it off once that program
  has ended.
- **Alternatives considered**: Comparing the program's name or command line, as the package does
  for `postmaster.pid` (pull request 25): there is no name to compare against here.

### 5. Closing the terminal stops the database from its own close signal

- **Decision**: When a command starts, `cli.main` registers `stop_server` to run when the
  process's terminal goes away (`chat_bridge/hangup.py`), once per process. On Windows that is a
  console control handler: when the console is closed, it runs `stop_server` in the thread Windows
  calls it on, and only then returns. On Linux and macOS it is a SIGHUP handler: it runs
  `stop_server`, then sets SIGHUP back to its default and raises it, so the process ends as it
  would have. Every other event and signal is left as it is.
- **Where it is registered**: Python lets only the main thread set a signal handler
  (`python/cpython@0d4bd512fc42:Doc/library/signal.rst:69`). `cli.main` runs on the main thread
  before any command; `open_engine` is not bound to it.
- **Why the service's own shutdown does not run**: Closing the console window or tab, or Task
  Manager's End task on it, sends `CTRL_CLOSE_EVENT` to every process attached to the console
  (`MicrosoftDocs/Console-Docs@8cf64f2ce929:docs/handlerroutine.md:54`). A handler that returns
  TRUE ends the process (`:72`); Windows waits up to 5,000 ms for it (`:84`). The C runtime turns
  every console event other than Ctrl+C into SIGBREAK, calls Python's handler and returns TRUE
  (Windows SDK 10.0.26100.0, `ucrt/misc/signal.cpp:163-210`). Python's handler only sets a flag
  for the main thread (`python/cpython@0d4bd512fc42:Modules/signalmodule.c:272-280`, `:347`),
  so the process ends before any Python code runs. A CPython core developer writes the same: the
  signal architecture cannot support `CTRL_CLOSE_EVENT`, because the C handler sets a flag and
  returns (bugs.python.org msg335056). uvicorn handles SIGINT, SIGTERM and SIGBREAK and no
  console event (`encode/uvicorn@20207aa454ab:uvicorn/server.py:45-50`, `:336`; in the installed
  version, `:45-50` and `:339`).
  Measured: the service ended 0.05 seconds after its console closed, with no shutdown logged
  (Runs).
- **Precedent**: The documentation describes this handler: it can do the cleanup, then return
  TRUE (`docs/handlerroutine.md:68-72`). libuv keeps its handler from returning on
  `CTRL_CLOSE_EVENT` so the program has time to clean up
  (`libuv/libuv@38a2ba80088e:src/win/signal.c:116-131`); Go's runtime does the same
  (`golang/go@632ee88eebae:src/runtime/os_windows.go:1122-1145`, from golang/go issue 41884,
  where the reporter writes that the Windows API expects the cleanup to run in the handler).
  The handler is registered through ctypes as CPython's own test registers one
  (`python/cpython@0d4bd512fc42:Lib/test/win_console_handler.py:18`, `:33-39`). No Python
  project was found that cleans up on `CTRL_CLOSE_EVENT`: GitHub code search needs a login and
  grep.app refused the request, so ray, salt, conda, PyInstaller and Jupyter were not searched.
- **Why the database is stopped in the handler, not by waking the service**: libuv and Go block
  and let the program's main loop clean up. Here the main loop is uvicorn's, whose shutdown waits
  up to five seconds for open connections and then five more for an answer being written
  (`SHUTDOWN_WAIT_SECONDS`), longer than the five seconds Windows waits. Stopping the database
  directly takes about half a second (Runs).
- **Linux and macOS**: SIGHUP means a hangup on the controlling terminal
  (`Doc/library/signal.rst:181-183`), and its default action ends the process with no Python code
  run. uvicorn handles it only in its multiprocess mode, as a restart of the workers
  (`encode/uvicorn@20207aa454ab:uvicorn/supervisors/multiprocess.py:264`), not in the one-process
  mode chat-bridge runs. watchdog's watchmedo stops on SIGHUP as on SIGTERM and SIGINT
  (`gorakhargosh/watchdog@33885d1615f8:src/watchdog/watchmedo.py:752-766`), added by pull
  request 912, "Add SIGHUP termination signal to watchmedo" (merged 2022-08-13), because tmux
  sends SIGHUP when a session is closed and watchmedo kept running. Ending the process with the
  same signal afterwards is what uvicorn does after its own shutdown
  (`encode/uvicorn@20207aa454ab:uvicorn/server.py:346`). The database is stopped in the handler,
  as on Windows, rather than by running uvicorn's shutdown, so the two systems behave the same.
- **`nohup` stays as it is**: `nohup` starts a program with SIGHUP set to be ignored
  (POSIX, `pubs.opengroup.org/onlinepubs/9799919799/utilities/nohup.html`: "At the time the named
  utility is invoked, the SIGHUP signal shall be set to be ignored."). Setting a handler would
  undo that, and a service started with `nohup` would stop when its terminal closed. So the
  handler is set only when SIGHUP is not ignored. glibc's manual does the same in its example,
  `if (signal (SIGHUP, termination_handler) == SIG_IGN) signal (SIGHUP, SIG_IGN);`, because
  "non-job-control shells often ignore certain signals when starting children, and it is
  important for the children to respect this" (The GNU C Library, Basic Signal Handling,
  `sourceware.org/glibc/manual/latest/html_node/Basic-Signal-Handling.html`, read 2026-12-02);
  asyncio replaces SIGINT's handler only while it is Python's default
  (`python/cpython@0d4bd512fc42:Lib/asyncio/runners.py:103-104`). watchmedo sets its handler
  without this check.
- **Task Manager**: Microsoft's documentation says Task Manager's End task on a console window
  sends the same close event (`docs/handlerroutine.md:54`). It was not measured: it cannot be
  done without opening a window on the machine, so neither the spec nor the README relies on it.
- **Other handlers in the process**: Windows calls the handlers last-registered first, until one
  returns TRUE (`docs/handlerroutine.md:66`). A library loaded after `cli.main` that registers a
  handler and returns TRUE on the close event would end the process before ours runs. Two of the
  installed native libraries import `SetConsoleCtrlHandler`: hf_xet, loaded only while the model
  is downloaded, and PyTorch's bundled libuv. hf_xet 1.8.0's handler marks Ctrl+C and always
  returns FALSE ("Always return false so the python signal handler still gets the signal",
  `huggingface/xet-core@e551f0a75f98:hf_xet/src/legacy/runtime.rs:31-44`, registered at
  `:47-62`); libuv returns FALSE on the close event when nothing watches SIGHUP
  (`src/win/signal.c:116-131`). Both pass the event on, so the close also stops the database
  while the model is being downloaded. Read from the code, not measured.
- **A narrow case left**: On Windows the handler runs on another thread and takes the package's
  lock, a lock between processes that is not meant to be shared by two threads of one process. If
  the console is closed at the moment the main thread holds it, while the server is being
  started, the handler may fail; it logs a line and the database is stopped by the next run. Read
  from the code, not measured.
- **Alternatives considered**: pywin32's `win32api.SetConsoleCtrlHandler` registers the same
  handler, but it adds a Windows-only dependency for one call. Leaving it to the next run, as for
  a forced end: closing the window is how many people stop a program, so the database would
  almost never stop for them. Registering in `open_engine`: it runs on any thread that opens the
  database, and setting a signal handler there could fail.

### 6. A forced end is left to the next run

- **Decision**: A process ended without running any of its code (`taskkill /F`, `kill -9`, a
  crash) does not stop the database; the next run that ends normally does (decision 2).
- **Rationale**: No code of the process runs. The package starts the server apart from the
  process that starts it, so that several processes can share it. The embedded PostgreSQL
  packages checked for other languages stop their server only on a normal exit: zonky's
  embedded-postgres through a JVM shutdown hook
  (`zonkyio/embedded-postgres@807ac5e312a0:src/main/java/io/zonky/test/db/postgres/embedded/EmbeddedPostgres.java:297`),
  leinelissen's embedded-postgres through an exit hook
  (`leinelissen/embedded-postgres@5bff05230e32:packages/embedded-postgres/src/index.ts:445-446`),
  pg-embed and postgresql-embedded when their value is dropped
  (`faokunega/pg-embed@e2d0722cd1e3:src/postgres.rs:127-130`,
  `theseus-rs/postgresql-embedded@5d93f1a31e55:postgresql_embedded/src/postgresql.rs:521-527`). None
  uses a job object, a parent-death signal or a watchdog. zonky's stops an orphaned server at its
  next start (`EmbeddedPostgres.java:442-466`), the same shape as decision 2.
- **Alternatives considered**: A Windows job object that ends the server with the process: the
  server would be killed, not stopped, while another process may still use it, and the package
  starts it apart from the process on purpose.

### 7. The process on the list is the one Python runs in

- **Fact**: The `python.exe` in the project's `.venv` is a launcher that starts the real Python as
  a child, and `uv run` and the `chat-bridge.exe` entry point also start it as a child. The pid on
  the list is that real Python's, not the launcher's. A measurement that kills a process has to
  kill that one: killing the launcher ended the real Python too, but its pid was not the one
  recorded (Runs, T001).

### 8. The service prints where the database is (T012)

- **Fact**: On Windows the package takes a free port from the operating system each time it
  starts the database (pixeltable-pgserver 0.7.2 as installed, `postgres_server.py:259-262`;
  `find_suitable_port`, `utils.py:349-357`). `get_server` has no port option
  (`postgres_server.py:371-377`), so the port cannot be fixed without patching the package.
- **Decision**: Print the address the database is at, when the service is ready and when a
  second start finds it already running. The address is read with the package's own reader of
  `postmaster.pid` (`PostmasterInfo.read_from_pgdata`, `utils.py:144-150`) and written as a
  connection string without a driver, with the port, the user and "no password" spelled out.
- **Precedent**: A server prints the address it listens on when it starts: uvicorn 0.54.0 as
  installed, `uvicorn/server.py:232` ("Uvicorn running on ..."); PostgreSQL itself logs
  "listening on IPv4 address ..., port N" in the database's log.
- **Rejected**: fixing the port. The package has no option for it; patching or copying the
  package is what FR-005 and "Not done" rule out.

## Runs

All runs were made on Windows 11 with Python 3.13.18. Each says below what it ran: processes
that only open the database, a stand-in service without the model, or the real command, once, on
an existing data folder with the model. None used the maintainer's own data folder. Scripts and
outputs are outside the repository.

### T001 and T007: a killed process, then a normal one (SC-003)

A child process opens the database; it is killed with `taskkill /F` by its own pid; a second
process opens the database and ends normally.

| | Before this feature | With this feature |
|---|---|---|
| Killed process running afterwards | no | no |
| Database running after the kill | yes | yes |
| List after the kill | the killed pid | the killed pid |
| Database running after the second process ended | yes | no |
| List after the second process ended | the killed pid | empty |

The first attempt before this feature killed the launcher, not the real Python (decision 7); it
was discarded and run again.

### Closing the console (SC-004)

These first runs used a stand-in for the command: the service's app, `create_app` without the
page, the prices or the model, under `uvicorn.run` with the same shutdown limit as `chat-bridge`,
started with the `.venv` Python after opening the database once, in a pseudo console; the pseudo
console is then closed. The run of the real command is below.

| | Without the close handler | With it |
|---|---|---|
| Service ended after the close | 0.05 s | 0.52 s |
| Shutdown logged by uvicorn | no | no |
| Database running afterwards | yes | no |
| List afterwards | the service's pid | empty |

"Without the close handler" had FR-001 to FR-004 in place; they do nothing at a close.

A child that registers a handler which writes a line, sleeps two seconds and writes another was
started in a pseudo console four ways and the console closed: through the `.venv` launcher, the
base Python, `uv run`, and `pytest.exe`, an entry point uv made the same way as
`chat-bridge.exe`. Every time the handler got the close event (event 2) and wrote its second
line two seconds later.

### On the final code

The first runs above were made while the pids were taken off on every `open_engine` and the
close handler was registered there. With the code as delivered (once per process and server;
the hangup handler registered as `cli.main` does), both were run again: after a killed process,
the second process's normal end stopped the database and left the list empty; closing the
console under the stand-in ended it after 0.41 s with the database stopped and the list empty.

### The real command (SC-004)

`uv run --no-sync chat-bridge --no-browser` was started in a pseudo console from the project
folder, on a 0.2.0 data folder built for an earlier run (nothing imported again, the page not
built again: its sources were unchanged) and the downloaded embedding model, once. The processes
under `uv` were `chat-bridge.exe`, `python.exe` and `python.exe`. The page answered 200 after
31.8 s, with the prices read and the model loaded. The console was then closed: the service's
process was gone after 0.2 s, the database was no longer running, its list was empty and port
8000 was free. The service's own output went to the measuring script's redirected output, not to
the pseudo console, which got only its title; the service was attached to that console all the
same, since closing it ended the service and stopped the database.

Linux is covered by the slow tests (SC-002), run once in the test container at delivery on
2026-12-02: 60 passed in 9 minutes 22 seconds, the two of this feature among them. Python warned
that the closed-terminal test forks a process that has threads, which may deadlock the child; the
child calls `os.execve` as its first step, and the warning is left as it is. The `nohup` check
(decision 5) was added after this run; the closed-terminal test was run once more on that code in
the test container on 2026-12-02: 1 passed in 4.76 s.
