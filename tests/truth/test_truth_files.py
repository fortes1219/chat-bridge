"""A file written in the sample files' layout: the 71 files' own values give back their bytes;
the rule for `event_time`; the latest files shown to the agent as examples, and the publisher names
the folder's files use."""

import re
from datetime import date
from pathlib import Path

import pytest
import yaml

from chat_bridge.truth.truth_files import (
    TRUTH_FOLDER,
    EventTimeError,
    Item,
    Section,
    SourceEntry,
    TruthFile,
    event_moment,
    examples,
    front_matter,
    publishers,
    render,
)

SAMPLES = sorted(TRUTH_FOLDER.glob("*.md"))
_ITEM = re.compile(r"^- (.*?) ?\[(s\d+)\]$")


def _file(front: dict[str, object], sections: tuple[Section, ...] = ()) -> TruthFile:
    sources = [
        entry
        for entry in front["sources"]  # type: ignore[attr-defined]
        if str(entry["id"]).startswith("s")
    ]
    return TruthFile(
        title=str(front["title"]),
        event_date=front["event_date"],  # type: ignore[arg-type]
        event_time=front.get("event_time"),  # type: ignore[arg-type]
        targets=tuple(front["targets"]),  # type: ignore[call-overload]
        markets=tuple(front["markets"]),  # type: ignore[call-overload]
        tickers=tuple(str(one) for one in front["tickers"]),  # type: ignore[attr-defined]
        exposure=tuple(front["exposure"]),  # type: ignore[call-overload]
        significance=str(front["significance"]),
        significance_reason="",
        keyword_groups=tuple(
            tuple(str(name) for name in group)
            for group in front["keyword_groups"]  # type: ignore[attr-defined]
        ),
        sources=tuple(
            SourceEntry(
                entry["id"],
                entry["url"],
                entry["publisher"],
                entry["published"],
                entry["accessed"],
                entry["lang"],
                entry["format"],
            )
            for entry in sources
        ),
        sections=sections,
    )


@pytest.mark.parametrize("path", SAMPLES, ids=[path.stem for path in SAMPLES])
def test_a_sample_files_front_matter_is_written_back_byte_for_byte(path: Path) -> None:
    head = path.read_text(encoding="utf-8").split("---\n", 2)[1]

    written = front_matter(_file(yaml.safe_load(head)))

    # The news sources; the data sources (d1, d2) are the market section's, which new files do
    # not have.
    assert written == head.split("  - id: d")[0]


def test_every_sample_item_line_is_written_back() -> None:
    lines = [
        line
        for path in SAMPLES
        for line in path.read_text(encoding="utf-8").split("\n")
        if _ITEM.match(line)
    ]
    items = []
    for line in lines:
        match = _ITEM.match(line)
        assert match is not None
        items.append(Item(match.group(1), match.group(2)))
    front = yaml.safe_load(SAMPLES[0].read_text(encoding="utf-8").split("---\n", 2)[1])

    text = render(_file(front, (Section("事件發生", tuple(items), ()),)))

    # The 71 sample files of 2026-11-18 have 510 items; files `truth` writes add to them.
    assert len(lines) >= 510
    assert [line for line in text.split("\n") if _ITEM.match(line)] == lines


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("2026-11-24T13:30:00", "no offset"),
        ("24 Nov 2026 13:30", "not an ISO 8601 time"),
        ("2026-11-23T23:30:00+08:00", "another day"),
    ],
)
def test_an_event_time_the_format_does_not_allow_is_refused(
    value: str, reason: str
) -> None:
    with pytest.raises(EventTimeError, match=reason):
        event_moment(value, date(2026, 11, 24))


def test_an_event_time_with_its_offset_is_the_moment() -> None:
    moment = event_moment("2026-11-24T13:30:00+08:00", date(2026, 11, 24))

    assert moment is not None
    assert moment.isoformat() == "2026-11-24T13:30:00+08:00"
    assert event_moment(None, date(2026, 11, 24)) is None


@pytest.mark.parametrize(
    "name",
    [
        # Both data sources, a note below the section's table, the closing line right after.
        "2026-11-16-bis-remote-access-chip-rule.md",
        # The later views right after the section.
        "2026-11-17-us-stocks-another-wipeout.md",
    ],
)
def test_the_latest_example_is_the_latest_file_without_a_market_section(
    tmp_path: Path, name: str
) -> None:
    text = (TRUTH_FOLDER / name).read_text(encoding="utf-8")
    (tmp_path / name).write_text(text, encoding="utf-8")
    (tmp_path / "2026-11-01-older.md").write_text("older\n", encoding="utf-8")
    data_sources = text.index("  - id: d1\n")
    front_end = text.index("---\n", data_sources)
    section = text.index("## 當日與之後的行情\n")
    later = text.find("\n## ", section)
    after = later + 1 if later != -1 else text.index("> significance 依據", section)

    older, shown = examples(tmp_path)

    assert older == "older\n"
    assert shown == (text[:data_sources] + text[front_end:section] + text[after:])
    assert "  - id: s1\n" in shown and "## 相關標的\n" in shown
    assert shown.endswith(text[text.index("> significance 依據") :])


def test_a_file_without_a_market_section_is_the_example_as_it_is(
    tmp_path: Path,
) -> None:
    new = render(
        _file(
            yaml.safe_load(SAMPLES[0].read_text(encoding="utf-8").split("---\n", 2)[1]),
            (Section("事件發生", (Item("A fact.", "s1"),), ()),),
        )
    )
    (tmp_path / "2026-12-01-new.md").write_text(new, encoding="utf-8")

    assert examples(tmp_path) == (new,)


def test_the_examples_are_the_three_latest_files_oldest_first(tmp_path: Path) -> None:
    for day in ("2026-11-02", "2026-11-01", "2026-11-04", "2026-11-03"):
        (tmp_path / f"{day}-event.md").write_text(f"{day}\n", encoding="utf-8")

    assert examples(tmp_path) == ("2026-11-02\n", "2026-11-03\n", "2026-11-04\n")
    assert examples(tmp_path / "none") == ()


def test_the_publishers_are_each_name_once_without_what_follows_the_bracket(
    tmp_path: Path,
) -> None:
    def write(name: str, sources: list[dict[str, str]]) -> None:
        front = yaml.safe_dump({"title": name, "sources": sources}, allow_unicode=True)
        (tmp_path / name).write_text(
            f"---\n{front}---\n\n## 事件發生\n", encoding="utf-8"
        )

    write(
        "2026-11-01-a.md",
        [
            {"id": "s1", "publisher": "中央社（記者張建中）"},
            {"id": "s2", "publisher": "Honolulu Star-Advertiser（Bloomberg News）"},
            {"id": "d1", "publisher": "Yahoo Finance chart API（程式下載的日線收盤）"},
        ],
    )
    write(
        "2026-11-02-b.md",
        [{"id": "s1", "publisher": "中央社"}, {"id": "s2", "publisher": "CNBC"}],
    )

    assert publishers(tmp_path) == ("中央社", "Honolulu Star-Advertiser", "CNBC")
