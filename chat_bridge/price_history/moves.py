"""A series' moves on an event's trading day and after, from its daily closes.

These are the values of an event's row in the chat's `<prices>` block (`block.py`): day 0, the
closes of the session before, of day 0, of the session after and of the fifth after, and what
the notes of the row say. The days are lined up as the sample news files' market sections were
(`docs/truth_format.md` section 7), and a change is worked out from two closes as those sections
worked it out, so the same closes give the same numbers.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from chat_bridge.price_history.closes import SeriesCloses
from chat_bridge.price_history.markets import DayZero


@dataclass(frozen=True)
class Move:
    aligned: date
    # Day 0; None when the data has no session on or after the aligned day yet.
    session: date | None
    # The event came while day 0's session was open.
    during: bool = False
    before_close: float | None = None
    close: float | None = None
    after_close: float | None = None
    fifth_close: float | None = None
    # The sessions from day −2 to day +5 the series has no close for, those whose close came
    # from the backup, and the ex-dividend days among them, each in order.
    missing: tuple[date, ...] = ()
    filled: tuple[date, ...] = ()
    dividends: tuple[date, ...] = ()


def change(before: float | None, after: float | None) -> float | None:
    """The change from one close to another, as a fraction; None when either is missing."""
    if before is None or after is None:
        return None
    return after / before - 1


def percent(before: float | None, after: float | None) -> float | None:
    """The change in percent, rounded to two places as the sample files' tables wrote it: a
    change that lands on a half rounds as their text did (2415 against 2400 is +0.63, not
    +0.62)."""
    fraction = change(before, after)
    return None if fraction is None else round(fraction * 100, 2)


def _at(days: Sequence[date], index: int) -> date | None:
    return days[index] if 0 <= index < len(days) else None


def move(found: SeriesCloses, zero: DayZero, days: Sequence[date]) -> Move:
    """The series' move for an event placed at `zero`, on its market's sessions `days`."""
    if zero.session is None:
        return Move(zero.aligned, None)
    index = days.index(zero.session)
    before, after, fifth = (_at(days, index + offset) for offset in (-1, 1, 5))
    # The sessions from day −2 to day +5 that the data has.
    window = days[max(index - 2, 0) : index + 6]

    def close(day: date | None) -> float | None:
        return None if day is None else found.closes.get(day)

    return Move(
        aligned=zero.aligned,
        session=zero.session,
        during=zero.during,
        before_close=close(before),
        close=close(zero.session),
        after_close=close(after),
        fifth_close=close(fifth),
        missing=tuple(day for day in window if day not in found.closes),
        filled=tuple(day for day in window if day in found.filled),
        dividends=tuple(
            day for day in sorted(found.dividends) if window[0] <= day <= window[-1]
        ),
    )
