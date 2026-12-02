"""Splitting Markdown into sections, and taking tables out of a section."""

from datetime import date, datetime, timedelta, timezone

import pytest

from chat_bridge.ingest.readers import RejectReason, UnreadableFileError
from chat_bridge.ingest.sections import SectionParts, parse_markdown, split_tables
from chat_bridge.ingest.service import MARKET_SECTION, is_market_section

TABLE = "| name | close |\n|---|---|\n| 台達電 | 1270 |"
OTHER_TABLE = "| index | change |\n|---|---|\n| SOX | -3.20% |"

# ------------------------------------------------------------------ Tables


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        pytest.param(
            "Plain text only.", SectionParts("Plain text only.", []), id="text only"
        ),
        pytest.param(TABLE, SectionParts("", [TABLE]), id="table only"),
        pytest.param(
            f"Before the table.\n\n{TABLE}\n\nAfter the table.",
            SectionParts("Before the table.\n\n\nAfter the table.", [TABLE]),
            id="text around a table",
        ),
        pytest.param(
            f"{TABLE}\n\nBetween.\n\n{OTHER_TABLE}",
            SectionParts("Between.", [TABLE, OTHER_TABLE]),
            id="two tables",
        ),
        pytest.param(
            f"```\n{TABLE}\n```",
            SectionParts(f"```\n{TABLE}\n```", []),
            id="table in a code block",
        ),
        pytest.param(
            "a | b | c\nno delimiter row here",
            SectionParts("a | b | c\nno delimiter row here", []),
            id="pipes without a table",
        ),
    ],
)
def test_tables_are_taken_out_of_the_text(content: str, expected: SectionParts) -> None:
    assert split_tables(content) == expected


# ---------------------------------------------------------------- Sections


def test_sections_keep_the_path_of_headings_above_them() -> None:
    document = parse_markdown(
        "Before any heading.\n\n# Event\n\nWhat happened.\n\n## Evidence\n\nThe numbers.\n",
        fallback_title="file",
    )

    assert [(s.heading, s.content) for s in document.sections] == [
        ("", "Before any heading."),
        ("Event", "What happened."),
        ("Event > Evidence", "The numbers."),
    ]


def test_a_heading_inside_a_code_block_does_not_start_a_section() -> None:
    document = parse_markdown(
        "# Real\n\n```\n# not a heading\n```\n", fallback_title="file"
    )

    assert [s.heading for s in document.sections] == ["Real"]


def test_front_matter_gives_the_title_and_keyword_groups() -> None:
    document = parse_markdown(
        "---\ntitle: From front matter\nkeyword_groups:\n  - [費半, SOX]\n---\n# Heading\n\nBody.\n",
        fallback_title="file",
    )

    assert document.title == "From front matter"
    assert document.keyword_groups == [["費半", "SOX"]]


@pytest.mark.parametrize(
    ("text", "title"),
    [
        pytest.param("# First heading\n\nBody.\n", "First heading", id="first heading"),
        pytest.param("Only body text.\n", "file", id="file name"),
    ],
)
def test_without_a_front_matter_title_the_title_falls_back(
    text: str, title: str
) -> None:
    assert parse_markdown(text, fallback_title="file").title == title


@pytest.mark.parametrize(
    ("front_matter", "expected"),
    [
        pytest.param("event_date: 2026-11-12", date(2026, 11, 12), id="bare date"),
        pytest.param('event_date: "2026-11-12"', date(2026, 11, 12), id="quoted date"),
        pytest.param("title: No date", None, id="no date"),
    ],
)
def test_front_matter_gives_the_event_date(
    front_matter: str, expected: date | None
) -> None:
    document = parse_markdown(
        f"---\n{front_matter}\n---\nBody.\n", fallback_title="file"
    )

    assert document.event_date == expected


@pytest.mark.parametrize(
    "front_matter",
    [
        pytest.param("title: [unclosed", id="broken YAML"),
        pytest.param("keyword_groups: not a list", id="wrong type"),
        # PyYAML raises a plain ValueError for these two; the batch must not stop.
        pytest.param("event_date: 2026-13-45", id="no such month"),
        pytest.param("event_date: 2026-02-30", id="no such day"),
        pytest.param('event_date: "2026-02-30"', id="no such day, quoted"),
        pytest.param("event_date: 2026-11-12 10:00:00", id="date with a time"),
        pytest.param("event_date: soon", id="not a date"),
        pytest.param("event_time: 2026-11-18T14:00:00", id="a moment without offset"),
        pytest.param("markets: TW", id="markets not a list"),
    ],
)
def test_invalid_front_matter_is_refused(front_matter: str) -> None:
    with pytest.raises(UnreadableFileError) as raised:
        parse_markdown(f"---\n{front_matter}\n---\nBody.\n", fallback_title="file")

    assert raised.value.reason == RejectReason.INVALID_FRONT_MATTER


@pytest.mark.parametrize(
    "event_time",
    [
        pytest.param("2026-11-18T14:00:00-05:00", id="as YAML writes a moment"),
        pytest.param('"2026-11-18T14:00:00-05:00"', id="quoted"),
    ],
)
def test_front_matter_gives_the_markets_and_the_moment(event_time: str) -> None:
    document = parse_markdown(
        f"---\nmarkets: [US, TW]\nevent_time: {event_time}\n---\nBody.\n",
        fallback_title="file",
    )

    assert document.markets == ["US", "TW"]
    assert document.event_time == datetime(
        2026, 11, 18, 14, 0, tzinfo=timezone(timedelta(hours=-5))
    )


def test_a_file_without_them_has_no_markets_and_no_moment() -> None:
    document = parse_markdown("---\ntitle: x\n---\nBody.\n", fallback_title="file")

    assert (document.markets, document.event_time) == ([], None)


NEWS_FRONT = """---
title: 測試事件
event_date: 2026-11-24
{event_time}markets: [TW, US]
keyword_groups:
  - [台股]
sources:
  - id: s1
    url: https://example.com/a
    publisher: Example
    published: 2026-11-24
    accessed: 2026-11-25
    lang: zh-TW
    format: html
---
"""
NEWS_BODY = """
## 事件發生

- 台股大漲。[s1]

## 影響股市證據

> 本檔讀過的來源沒有寫。

## 相關標的

> 本檔讀過的來源沒有點名個別標的。

## 後續與不同說法

- 之後的看法。[s1]

> significance 依據（supporting）：測試。
"""


def test_a_news_file_with_event_time_has_its_moment_and_the_same_sections() -> None:
    with_time, without = (
        parse_markdown(NEWS_FRONT.format(event_time=line) + NEWS_BODY, "fallback")
        for line in ("event_time: 2026-11-24T13:30:00+08:00\n", "")
    )

    assert with_time.sections == without.sections
    assert with_time.event_date == date(2026, 11, 24)
    assert with_time.event_time == datetime(
        2026, 11, 24, 13, 30, tzinfo=timezone(timedelta(hours=8))
    )
    assert without.event_time is None


@pytest.mark.parametrize(
    ("heading", "is_market"),
    [
        (MARKET_SECTION, True),
        (f"報告 > {MARKET_SECTION}", True),
        (f"{MARKET_SECTION}之外", False),
        ("事件發生", False),
    ],
)
def test_a_market_section_is_known_by_its_own_heading(
    heading: str, is_market: bool
) -> None:
    assert is_market_section(heading) is is_market
