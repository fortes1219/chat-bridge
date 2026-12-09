"""The embedded database stops after a run that was killed (spec 022)."""

import asyncio
import os
import select
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import psutil
import pytest
from pixeltable_pgserver.postgres_server import PostgresServer
from pixeltable_pgserver.utils import DiskList, PostmasterInfo

from chat_bridge import database, hangup
from chat_bridge.config import LOCAL_DATA_ENV
from tests.utils import using_local_data

OWN = os.getpid()
ENDED = 4_000_001
OTHER = 4_000_002


class RecordingLock:
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def __enter__(self) -> None:
        self.events.append("lock")

    def __exit__(self, *_: object) -> None:
        self.events.append("unlock")


class RecordingList(DiskList):
    def __init__(self, path: Path, events: list[str]) -> None:
        super().__init__(path)
        self.events = events

    def put(self, values: list[int]) -> None:
        self.events.append(f"write {values}")
        super().put(values)


class StandInServer:
    """The parts of the package's server the code under test uses; hashable, as a real one is."""

    def __init__(self, users: RecordingList, events: list[str]) -> None:
        self.global_process_id_list = users
        self._lock = RecordingLock(events)
        self.cleanup: Callable[[], None] = lambda: events.append(
            f"cleanup {users._get()}"
        )


def _server(folder: Path, pids: list[int], events: list[str]) -> Any:
    users = RecordingList(folder / ".handle_pids.json", events)
    DiskList.put(users, pids)
    return StandInServer(users, events)


@pytest.fixture
def ended_pid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(database, "process_is_running", lambda pid: pid != ENDED)


@pytest.mark.usefixtures("ended_pid")
def test_ended_pids_are_taken_off_under_the_lock(tmp_path: Path) -> None:
    events: list[str] = []
    server = _server(tmp_path, [ENDED, OWN, OTHER], events)

    database._forget_ended_processes(server)

    assert events == ["lock", f"write {[OWN, OTHER]}", "unlock"]
    assert server.global_process_id_list._get() == [OWN, OTHER]


@pytest.mark.usefixtures("ended_pid")
def test_a_list_of_running_processes_is_left_as_it_is(tmp_path: Path) -> None:
    events: list[str] = []
    server = _server(tmp_path, [OWN, OTHER], events)

    database._forget_ended_processes(server)

    assert events == ["lock", "unlock"]
    assert server.global_process_id_list._get() == [OWN, OTHER]


@pytest.mark.usefixtures("ended_pid")
def test_stopping_takes_ended_pids_off_before_the_last_process_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[str] = []
    pgdata = tmp_path / "pgdata"
    pgdata.mkdir()
    (pgdata / "PG_VERSION").write_text("16")
    server = _server(pgdata, [ENDED, OWN], events)
    monkeypatch.setattr(database, "get_server", lambda *_, **__: server)

    with using_local_data(tmp_path):
        database.stop_server()

    assert events[-1] == f"cleanup {[OWN]}"


@pytest.mark.usefixtures("ended_pid")
def test_opening_takes_ended_pids_off_once_before_using_the_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[str] = []
    server = _server(tmp_path, [ENDED, OWN], events)
    monkeypatch.setattr(database, "get_server", lambda *_, **__: server)

    async def ensure_database(_: Any) -> None:
        events.append(f"use {server.global_process_id_list._get()}")
        raise RuntimeError("stop here")

    monkeypatch.setattr(database, "_ensure_database", ensure_database)

    async def open_engine() -> None:
        async with database.open_engine():
            pass

    for _ in range(2):
        with pytest.raises(RuntimeError, match="stop here"):
            asyncio.run(open_engine())

    assert events == [
        "lock",
        f"write {[OWN]}",
        "unlock",
        f"use {[OWN]}",
        f"use {[OWN]}",
    ]


def test_a_hangup_stops_the_database_and_is_watched_once_per_process(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    watched: list[object] = []
    monkeypatch.setattr(hangup, "on_hangup", watched.append)
    database.stop_on_hangup.cache_clear()
    try:
        database.stop_on_hangup()
        database.stop_on_hangup()
    finally:
        database.stop_on_hangup.cache_clear()

    assert watched == [database.stop_server]


TCP_PID = ["23456", "{pgdata}", "1796535940", "61134", "", "127.0.0.1", "", "ready"]
SOCKET_PID = ["23456", "{pgdata}", "1796535940", "5432", "/tmp/pg", "", "", "ready"]


def _postmaster(
    monkeypatch: pytest.MonkeyPatch, pgdata: Path, lines: list[str], running: bool
) -> None:
    """A postmaster.pid in a folder of its own; whether its server runs is set, not looked up."""
    monkeypatch.setattr(database, "pgdata_dir", lambda: pgdata)

    def process_meta(info: PostmasterInfo, _data_dir: Path) -> None:
        info.process = object() if running else None  # type: ignore[assignment]

    monkeypatch.setattr(PostmasterInfo, "_init_process_meta", process_meta)
    text = "\n".join(line.format(pgdata=pgdata.as_posix()) for line in lines)
    (pgdata / "postmaster.pid").write_text(text + "\n", encoding="utf-8")


def test_the_address_of_a_running_database_has_its_port(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _postmaster(monkeypatch, tmp_path, TCP_PID, running=True)

    assert database.address() == database.Address(
        "postgresql://postgres:@127.0.0.1:61134/chat_bridge", 61134
    )


def test_a_database_on_a_socket_has_no_port(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _postmaster(monkeypatch, tmp_path, SOCKET_PID, running=True)

    assert database.address() == database.Address(
        f"postgresql://postgres:@/chat_bridge?host={Path('/tmp/pg')}", None
    )


def test_a_stopped_database_has_no_address(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _postmaster(monkeypatch, tmp_path, TCP_PID, running=False)
    assert database.address() is None

    (tmp_path / "postmaster.pid").unlink()
    assert database.address() is None


def test_the_package_still_has_the_lock_and_the_reader_used() -> None:
    assert hasattr(PostgresServer, "_lock")
    assert callable(DiskList._get)


# A child that opens the database, says its pid, and waits to be killed.
CHILD = """
import asyncio, os, time
from chat_bridge.database import open_engine

async def main():
    async with open_engine():
        pass

asyncio.run(main())
print(os.getpid(), flush=True)
time.sleep(600)
"""


def _server_pid(pgdata: Path) -> int | None:
    path = pgdata / "postmaster.pid"
    return int(path.read_text().splitlines()[0]) if path.exists() else None


@pytest.mark.slow
def test_the_database_stops_after_a_killed_run(tmp_path: Path) -> None:
    folder = tmp_path / "local_data"
    folder.mkdir()
    pgdata = folder / "pgdata"
    env = {**os.environ, LOCAL_DATA_ENV: str(folder)}
    child = subprocess.Popen(
        [sys.executable, "-c", CHILD], env=env, stdout=subprocess.PIPE, text=True
    )
    server: int | None = None
    try:
        assert child.stdout is not None
        killed = int(child.stdout.readline())
        server = _server_pid(pgdata)
        assert server is not None
        child.kill()
        child.wait(30)
        assert not psutil.pid_exists(killed)
        assert psutil.pid_exists(server)

        async def open_and_close() -> None:
            async with database.open_engine():
                pass

        with using_local_data(folder):
            asyncio.run(open_and_close())
            database.stop_server()

        assert not psutil.pid_exists(server)
    finally:
        child.kill()
        if server is not None and psutil.pid_exists(server):
            psutil.Process(server).terminate()


# A child that watches for its terminal going away as `chat-bridge` does, opens the database,
# says it is ready, and waits.
HANGUP_CHILD = """
import asyncio, os, time
from chat_bridge.database import open_engine, stop_on_hangup

stop_on_hangup()

async def main():
    async with open_engine():
        pass

asyncio.run(main())
print("ready", flush=True)
time.sleep(600)
"""


def _read_until(fd: int, marker: bytes, seconds: float = 120) -> bytes:
    deadline = time.monotonic() + seconds
    data = b""
    while marker not in data:
        remaining = deadline - time.monotonic()
        assert remaining > 0, data
        if select.select([fd], [], [], remaining)[0]:
            try:
                data += os.read(fd, 1024)
            except OSError:
                pytest.fail(f"the child ended before it was ready: {data!r}")
    return data


@pytest.mark.slow
def test_closing_the_terminal_stops_the_database(tmp_path: Path) -> None:
    if sys.platform == "win32":
        pytest.skip("a closed terminal is SIGHUP on Linux and macOS")
    import pty  # not on Windows: it needs termios

    folder = tmp_path / "local_data"
    folder.mkdir()
    pgdata = folder / "pgdata"
    env = {**os.environ, LOCAL_DATA_ENV: str(folder)}
    # The child runs in a terminal of its own; closing the terminal's other end hangs it up.
    child, terminal = pty.fork()
    if child == 0:
        os.execve(sys.executable, [sys.executable, "-c", HANGUP_CHILD], env)
    server: int | None = None
    try:
        _read_until(terminal, b"ready")
        server = _server_pid(pgdata)
        assert server is not None
        assert psutil.pid_exists(server)

        os.close(terminal)
        terminal = -1
        _, status = os.waitpid(child, 0)

        assert os.WIFSIGNALED(status)
        assert os.WTERMSIG(status) == signal.SIGHUP
        assert not psutil.pid_exists(server)
        assert DiskList(pgdata / ".handle_pids.json")._get() == []
    finally:
        if terminal != -1:
            os.close(terminal)
        if psutil.pid_exists(child):
            os.kill(child, signal.SIGKILL)
        if server is not None and psutil.pid_exists(server):
            psutil.Process(server).terminate()
