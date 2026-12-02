# Implementation Plan: The database stops after a killed run

**Spec**: [spec.md](spec.md)

## Summary

`chat_bridge/database.py` gets a helper that takes ended pids off the embedded database's list,
under the package's lock. `open_engine` calls it the first time a process uses a given server;
`stop_server` calls it before the package's own check for the last process.

`chat_bridge/hangup.py` runs a cleanup when the process's terminal goes away: from the console's
close event on Windows, from SIGHUP on Linux and macOS. `cli.main` registers `stop_server` with
it once per process, from the main thread, before any command runs.

## Technical Context

- Python 3.11 or later.
- No package is added: pixeltable-pgserver and psutil are already dependencies; ctypes and
  signal are part of Python.
- Cost: reading one small JSON list and asking whether each listed pid runs, once per process and
  server when the database is first opened, and once when the service stops it. The list holds the
  processes that use the database at that moment, usually one or two. The hangup handler is
  registered once per process and runs only when the terminal goes away.

## Files

- `chat_bridge/database.py`: the helper; the calls in `open_engine` and `stop_server`;
  `stop_on_hangup`.
- `chat_bridge/hangup.py`: the console close handler, the SIGHUP handler and their registration.
- `chat_bridge/cli.py`: `stop_on_hangup()` after the arguments are parsed.
- `tests/test_database.py`: fast tests for the helper, the two calls and the registration; slow
  tests for a killed process and for a closed terminal on a real embedded database.
- `tests/test_hangup.py`: fast tests for the two handlers and the registration.
- `README.md`, `README_tzh.md`: what happens to the database on Ctrl+C, on closing the terminal,
  and on a forced end, after "Press Ctrl+C to stop the service".
