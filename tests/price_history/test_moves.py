"""A series' move around an event, from fixed closes worked out by hand: the rows the chat's
price lookup gives, lined up as the sample files' market sections are."""

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from chat_bridge.price_history.closes import Closes, SeriesCloses, sessions
from chat_bridge.price_history.markets import (
    Backup,
    Market,
    MarketSeries,
    Series,
    by_date,
    by_moment,
)
from chat_bridge.price_history.moves import Move, move, percent

TAIPEI = ZoneInfo("Asia/Taipei")
NEW_YORK = ZoneInfo("America/New_York")
US = Market("US", "美股", NEW_YORK, time(9, 30), time(16))
TW = Market("TW", "台股", TAIPEI, time(9), time(13, 30))
TAIEX = Series("^TWII", "加權指數", TW, Backup("finmind", "TAIEX"))
SP500 = Series("^GSPC", "S&P 500", US, None)
LISTED = MarketSeries((US, TW), (TAIEX, SP500))


def _closes(values: dict[int, float], **kwargs: object) -> SeriesCloses:
    found = SeriesCloses(
        closes={date(2026, 11, day): close for day, close in values.items()}
    )
    for name, days in kwargs.items():
        getattr(found, name).update(date(2026, 11, day) for day in days)  # type: ignore[attr-defined]
    return found


# The TAIEX closes of 2026-11-18 to 2026-11-25, and the S&P 500's of the same days.
TAIEX_CLOSES = {
    18: 40194.91,
    19: 38426.89,
    20: 36033.29,
    23: 36811.89,
    24: 40122.35,
    25: 38195.43,
}
SP500_CLOSES = {18: 7330.0, 19: 7183.0, 20: 6910.39, 23: 7237.9, 24: 7200.0, 25: 7180.0}


def _both(**taiex: object) -> Closes:
    return {"^TWII": _closes(TAIEX_CLOSES, **taiex), "^GSPC": _closes(SP500_CLOSES)}


def _moved(
    one: Series,
    closes: Closes,
    moment: datetime | None = None,
    by: tuple[Market, date] | None = None,
    listed: MarketSeries = LISTED,
) -> Move:
    """The series' move for an event at `moment`, or by the date rule from `by`."""
    days = sessions(one.market, listed.series, closes)
    if moment is not None:
        zero = by_moment(one.market, moment, days)
    else:
        assert by is not None
        zero = by_date(one.market, by[0], by[1], days)
    return move(closes[one.symbol], zero, days)


def _day(day: int) -> date:
    return date(2026, 11, day)


def test_a_market_day_event_gives_the_changes_worked_out_by_hand() -> None:
    moved = _moved(TAIEX, _both(), datetime(2026, 11, 24, 13, 30, tzinfo=TAIPEI))

    assert (moved.aligned, moved.session) == (_day(24), _day(24))
    # The close of 2026-11-23, the session before.
    assert (moved.before_close, moved.close) == (36811.89, 40122.35)
    # 40122.35 / 36811.89, 38195.43 / 40122.35; day +5 is not in the data.
    assert percent(moved.before_close, moved.close) == 8.99
    assert percent(moved.close, moved.after_close) == -4.80
    assert percent(moved.before_close, moved.fifth_close) is None
    assert (moved.during, moved.missing, moved.filled, moved.dividends) == (
        False,
        (),
        (),
        (),
    )


def test_an_event_during_the_us_session_reaches_taiwan_the_next_day() -> None:
    moment = datetime(2026, 11, 18, 14, 0, tzinfo=NEW_YORK)

    us, tw = _moved(SP500, _both(), moment), _moved(TAIEX, _both(), moment)

    assert (us.session, tw.session) == (_day(18), _day(19))
    assert (us.during, tw.during) == (True, False)


def test_a_day_0_the_data_does_not_have_yet_has_no_session() -> None:
    moved = _moved(SP500, _both(), datetime(2026, 11, 25, 16, 30, tzinfo=NEW_YORK))

    assert moved == Move(_day(25), None)


def test_a_day_from_the_backup_is_named() -> None:
    moved = _moved(
        TAIEX, _both(filled=[24]), datetime(2026, 11, 24, 13, 30, tzinfo=TAIPEI)
    )

    assert moved.filled == (_day(24),)


def test_a_session_a_series_lacks_is_named_and_has_no_close() -> None:
    lacking = {day: close for day, close in TAIEX_CLOSES.items() if day != 23}
    # The day is a Taiwan session: another Taiwan series closed on it.
    other = Series("2330.TW", "台積電 2330", TW, None)
    listed = MarketSeries((US, TW), (TAIEX, other, SP500))
    closes = {
        "^TWII": _closes(lacking),
        "2330.TW": _closes(dict.fromkeys(TAIEX_CLOSES, 2000.0)),
        "^GSPC": _closes(SP500_CLOSES),
    }

    moved = _moved(
        TAIEX, closes, datetime(2026, 11, 24, 13, 30, tzinfo=TAIPEI), listed=listed
    )

    # The session before, 2026-11-23, has no close for this series.
    assert moved.before_close is None
    assert percent(moved.before_close, moved.close) is None
    assert moved.missing == (_day(23),)


def test_an_ex_dividend_day_in_the_window_is_named() -> None:
    moved = _moved(
        TAIEX, _both(dividends=[25]), datetime(2026, 11, 24, 13, 30, tzinfo=TAIPEI)
    )

    assert moved.dividends == (_day(25),)


def test_a_change_on_a_half_rounds_as_the_earlier_files_do() -> None:
    closes = {
        "^TWII": _closes({20: 2390.0, 23: 2400.0, 24: 2415.0, 25: 2420.0}),
        "^GSPC": _closes(SP500_CLOSES),
    }

    moved = _moved(TAIEX, closes, datetime(2026, 11, 24, 13, 30, tzinfo=TAIPEI))

    # Day 0's 2415 against the session before's 2400 is +0.625%, written +0.63 in the earlier
    # files.
    assert (moved.before_close, moved.close) == (2400.0, 2415.0)
    assert percent(moved.before_close, moved.close) == 0.63


def test_by_date_a_us_event_reaches_taiwan_the_next_day() -> None:
    us = _moved(SP500, _both(), by=(US, _day(19)))
    tw = _moved(TAIEX, _both(), by=(US, _day(19)))

    assert (us.aligned, tw.aligned) == (_day(19), _day(20))


def test_by_date_an_event_on_a_day_without_a_session_takes_the_next_one() -> None:
    moved = _moved(SP500, _both(), by=(US, _day(21)))

    assert (moved.aligned, moved.session) == (_day(21), _day(23))
