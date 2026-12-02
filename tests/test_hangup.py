"""A closed terminal still gets its cleanup (spec 022). The close itself comes from the operating
system: the slow test closes a terminal on Linux, and the runs that closed a console on Windows
are in the spec's research."""

import logging
import signal
import sys
from typing import Any

import pytest

from chat_bridge import hangup
from chat_bridge.hangup import CTRL_CLOSE_EVENT, console_close_handler, sighup_handler

CTRL_C_EVENT = 0
CTRL_BREAK_EVENT = 1


def test_a_closed_console_runs_the_cleanup_and_is_handled() -> None:
    done: list[str] = []
    handle = console_close_handler(lambda: done.append("stopped"))

    assert handle(CTRL_CLOSE_EVENT) is True
    assert done == ["stopped"]


@pytest.mark.parametrize("event", [CTRL_C_EVENT, CTRL_BREAK_EVENT])
def test_other_console_events_are_left_to_python(event: int) -> None:
    done: list[str] = []
    handle = console_close_handler(lambda: done.append("stopped"))

    assert handle(event) is False
    assert done == []


def test_a_failed_cleanup_is_logged_and_the_event_still_handled(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def cleanup() -> None:
        raise RuntimeError("pg_ctl failed")

    with caplog.at_level(logging.ERROR, logger=hangup.__name__):
        assert console_close_handler(cleanup)(CTRL_CLOSE_EVENT) is True

    assert "pg_ctl failed" in caplog.text


def test_sighup_runs_the_cleanup_then_ends_the_process_as_sighup_does(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[Any] = []
    monkeypatch.setattr(signal, "signal", lambda *args: events.append(("set", *args)))
    monkeypatch.setattr(
        signal, "raise_signal", lambda signum: events.append(("raise", signum))
    )
    hangup_signal = 1

    sighup_handler(lambda: events.append("stopped"))(hangup_signal, None)

    assert events == [
        "stopped",
        ("set", hangup_signal, signal.SIG_DFL),
        ("raise", hangup_signal),
    ]


@pytest.mark.parametrize(
    ("found", "watched"), [(signal.SIG_DFL, [1]), (signal.SIG_IGN, [])]
)
def test_linux_and_macos_watch_sighup_unless_it_is_ignored(
    monkeypatch: pytest.MonkeyPatch, found: Any, watched: list[int]
) -> None:
    """`nohup` starts a program with SIGHUP ignored; that stays."""
    set_for: list[int] = []
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(signal, "SIGHUP", 1, raising=False)
    monkeypatch.setattr(signal, "getsignal", lambda _: found)
    monkeypatch.setattr(signal, "signal", lambda *args: set_for.append(args[0]))

    hangup.on_hangup(lambda: None)

    assert set_for == watched


def test_windows_watches_the_console_closing(monkeypatch: pytest.MonkeyPatch) -> None:
    watched: list[Any] = []
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(hangup, "_on_console_close", watched.append)

    def cleanup() -> None:
        pass

    hangup.on_hangup(cleanup)

    assert watched == [cleanup]
