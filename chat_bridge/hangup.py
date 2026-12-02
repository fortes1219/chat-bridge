"""Finish a cleanup when the terminal goes away: its window or tab is closed.

On Linux and macOS, a closed terminal sends SIGHUP, whose default ends the process at once, with
no cleanup. watchdog's watchmedo stops on SIGHUP as on SIGTERM for that reason. The handler here
runs the cleanup, then ends the process as SIGHUP would, as uvicorn raises a stop signal again
after its own shutdown.

On Windows, closing the console sends CTRL_CLOSE_EVENT to every process attached to it, and
Windows ends a process once its handler returns, or after five seconds. Python turns the event
into SIGBREAK, but its C handler only sets a flag and returns, so Windows ends the process before
any Python code runs. Microsoft's HandlerRoutine documentation has the handler do the cleanup and
return afterwards; libuv, which calls this event SIGHUP too, and Go's runtime keep their handler
from returning for the same reason. The handler here runs the cleanup in the thread Windows calls
it on and returns only then.
"""

import logging
import signal
import sys
from collections.abc import Callable
from types import FrameType

logger = logging.getLogger(__name__)

CTRL_CLOSE_EVENT = 2

# ctypes frees a callback that nothing refers to; Windows would then call freed memory.
_registered: list[object] = []


def _run(cleanup: Callable[[], None]) -> None:
    try:
        cleanup()
    except Exception:
        # The terminal is going away, but the log may still reach a file or a pipe.
        logger.exception("The cleanup before the terminal went away failed.")


def console_close_handler(cleanup: Callable[[], None]) -> Callable[[int], bool]:
    """Windows: on a closed console, run the cleanup and report the event handled; leave every
    other event, Ctrl+C and Ctrl+Break among them, to the handlers Python installed."""

    def handle(event: int) -> bool:
        if event != CTRL_CLOSE_EVENT:
            return False
        _run(cleanup)
        return True

    return handle


def sighup_handler(
    cleanup: Callable[[], None],
) -> Callable[[int, FrameType | None], None]:
    """Linux and macOS: run the cleanup, then end the process as SIGHUP's default does."""

    def handle(signum: int, _frame: FrameType | None) -> None:
        _run(cleanup)
        signal.signal(signum, signal.SIG_DFL)
        signal.raise_signal(signum)

    return handle


def _on_console_close(cleanup: Callable[[], None]) -> None:
    import ctypes
    from ctypes import wintypes

    handler_routine = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
    set_handler = ctypes.windll.kernel32.SetConsoleCtrlHandler
    set_handler.argtypes = (handler_routine, wintypes.BOOL)
    set_handler.restype = wintypes.BOOL
    routine = handler_routine(console_close_handler(cleanup))
    if set_handler(routine, True):
        _registered.append(routine)
    else:
        logger.warning(
            "Could not watch for the console closing; the cleanup runs on a normal exit only."
        )


def on_hangup(cleanup: Callable[[], None]) -> None:
    """Run `cleanup` when this process's terminal goes away. Call it from the main thread, as
    Python's signal module requires.

    A SIGHUP that was set to be ignored when the process started, as `nohup` sets it, is left
    ignored: whoever started the process meant it to outlive its terminal. glibc's manual asks a
    program to keep a signal it finds ignored, and asyncio replaces SIGINT's handler only while
    it is still Python's default.
    """
    if sys.platform == "win32":
        _on_console_close(cleanup)
    elif signal.getsignal(signal.SIGHUP) != signal.SIG_IGN:
        signal.signal(signal.SIGHUP, sighup_handler(cleanup))
