"""An event made into a truth file with a stand-in agent and stored pages (spec SC-001, SC-002):
the file section by section, with no market section, each refusal, the second asking, a run
stopped part way."""

import asyncio
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml

from chat_bridge.chat.programs import ProgramError
from chat_bridge.truth.maker import ATTEMPTS, EventOutcome
from chat_bridge.truth.record import TRIM
from chat_bridge.truth.rules import read_rules
from chat_bridge.truth.truth_files import PART_SUFFIX, folder_events
from tests.truth.stand_ins import (
    CNA,
    FED,
    Program,
    make,
    maker,
    record,
)


def _make(
    folder: Path,
    program: Program,
    conversions: Path | None = None,
    told: list[str] | None = None,
) -> EventOutcome:
    built = maker(folder, program, conversions=conversions)
    return asyncio.run(make(built, told=told))


def _sections(text: str) -> list[str]:
    return [line for line in text.split("\n") if line.startswith("## ")]


def test_a_two_source_event_becomes_one_file_in_the_format(tmp_path: Path) -> None:
    conversions = tmp_path / "number_conversions.md"
    conversions.write_text(
        "| 檔名 | 來源原寫法 | 轉成 | 註 |\n|---|---|---|---|\n", encoding="utf-8"
    )
    folder = tmp_path / "truth"

    program = Program([record()])

    outcome = _make(folder, program, conversions=conversions)

    # One run of the program for the event: no second reader.
    assert len(program.asked) == 1

    assert outcome.kind == "written"
    path = folder / "2026-11-24-fed-holds-taiex-rises.md"
    assert outcome.path == path
    text = path.read_text(encoding="utf-8")
    front = yaml.safe_load(text.split("---\n")[1])
    assert list(front) == [
        "title",
        "event_date",
        "targets",
        "markets",
        "tickers",
        "exposure",
        "significance",
        "keyword_groups",
        "sources",
    ]
    # No data source: a new file has no market section (spec 021, FR-012).
    assert [source["id"] for source in front["sources"]] == ["s1", "s2"]
    s1, s2 = front["sources"][:2]
    assert (s1["url"], s1["published"], s1["lang"], s1["format"]) == (
        FED.url,
        FED.published,
        "en",
        "html",
    )
    assert (s2["url"], s2["published"], s2["publisher"]) == (
        CNA.url,
        "unknown",
        "中央社",
    )
    assert 'tickers: ["2330"]' in text and "targets: [2, 1]" in text
    assert text.count("    accessed: 2026-11-26\n") == 2 and "&id" not in text
    assert _sections(text) == [
        "## 事件發生",
        "## 影響股市證據",
        "## 相關標的",
        "## 後續與不同說法",
    ]
    # The source mark right after a full-width full stop, one space after anything else.
    assert "- 台積電上漲3%。[s2]\n" in text
    assert (
        "- The Federal Reserve kept its benchmark rate at 3.75% to 4% on Wednesday. [s1]\n"
        in text
    )
    assert "passage" not in text and "新台幣1兆2129.57億元" not in text
    assert text.endswith("> significance 依據（supporting）：測試用的事件。\n")
    assert "當日與之後的行情" not in text and "|" not in text
    assert conversions.read_text(encoding="utf-8").endswith(
        "| 2026-11-24-fed-holds-taiex-rises | 新台幣1兆2129.57億元 | NT$1.212957 trillion | 成交值 |\n"
    )


def test_an_empty_section_has_its_note_and_an_uncited_source_is_left_out(
    tmp_path: Path,
) -> None:
    def only_the_fed(made: dict[str, Any]) -> None:
        sections = made["sections"]
        sections[1]["items"], sections[2]["items"] = [], []
        sections[1]["notes"] = ["本檔讀過的來源沒有記載股市變動。"]
        sections[2]["notes"] = ["本檔讀過的來源沒有點名個別標的。"]
        made["title"] = "聯準會利率維持不變"
        made["conversions"] = []

    outcome = _make(tmp_path, Program([record(only_the_fed)]))

    assert outcome.path is not None
    text = outcome.path.read_text(encoding="utf-8")
    assert (
        "## 影響股市證據\n\n> 本檔讀過的來源沒有記載股市變動。\n\n## 相關標的" in text
    )
    front = yaml.safe_load(text.split("---\n")[1])
    assert [source["url"] for source in front["sources"]] == [FED.url]


def _passage_elsewhere(made: dict[str, Any]) -> None:
    made["sections"][2]["items"][0]["passage"] = "台積電下跌5%"


def _wrong_language(made: dict[str, Any]) -> None:
    made["sections"][2]["items"][0]["text"] = "TSMC rose 3%."


def _unknown_word(made: dict[str, Any]) -> None:
    made["exposure"] = ["fed_policy", "crypto"]


def _unlisted_target(made: dict[str, Any]) -> None:
    made["targets"] = [9]


def _unlisted_market(made: dict[str, Any]) -> None:
    made["markets"] = ["JP"]


def _unconverted(made: dict[str, Any]) -> None:
    made["sections"][1]["items"][0]["text"] = "成交值新台幣1兆2129.57億元。"


def _dots_inside_quote(made: dict[str, Any]) -> None:
    made["sections"][0]["items"][0]["text"] = (
        'The Fed: "The Federal Reserve kept its benchmark rate..."'
    )


def _stop_moved_passage_elsewhere(made: dict[str, Any]) -> None:
    item = made["sections"][0]["items"][0]
    item["text"] = 'The Fed: "The Federal Reserve kept its benchmark rate."'
    item["passage"] = "The Federal Reserve raised its benchmark rate."


_FED_PASSAGE = (
    "The Federal Reserve kept its benchmark rate at 3.75% to 4% on Wednesday."
)
_NOTE = ["本檔讀過的來源沒有這一類的事。"]


def _fed(text: str = _FED_PASSAGE) -> dict[str, str]:
    """An item from the Fed's page, written as `text`."""
    return {"text": text, "source": "s1", "passage": _FED_PASSAGE}


def _cna(text: str = "台積電上漲3%。") -> dict[str, str]:
    """An item from CNA's page, written as `text`."""
    return {"text": text, "source": "s2", "passage": "台積電上漲3%"}


def _twelve_items(made: dict[str, Any]) -> None:
    sections = made["sections"]
    sections[0]["items"] = [_fed()] * 6
    sections[1]["items"] = [_cna()] * 4


def _seven_in_one_section(made: dict[str, Any]) -> None:
    made["sections"][0]["items"] = [_fed()] * 7


def _long_title(made: dict[str, Any]) -> None:
    made["title"] = "A" * 64


def _four_targets(made: dict[str, Any]) -> None:
    made["targets"] = [1, 2, 3, 4]


def _six_exposure_words(made: dict[str, Any]) -> None:
    made["exposure"] = list(read_rules().exposure[:6])


def _nine_tickers(made: dict[str, Any]) -> None:
    made["tickers"] = [str(number) for number in range(2330, 2339)]


def _seventeen_keyword_groups(made: dict[str, Any]) -> None:
    made["keyword_groups"] = [[f"name {number}"] for number in range(17)]


def _long_keyword_names(made: dict[str, Any]) -> None:
    made["keyword_groups"] = [["A" * 150, "B" * 46]]


def _no_material_beside_items(made: dict[str, Any]) -> None:
    made["no_material"] = "Nothing here."


def _items_with(made: dict[str, Any], characters: int) -> None:
    """The record's items made 6 of 199 characters and one of the rest."""
    sections = made["sections"]
    sections[0]["items"] = [_fed("A" * 199)] * 6
    sections[1]["items"], sections[1]["notes"] = [], _NOTE
    sections[2]["items"], sections[2]["notes"] = [], _NOTE
    sections[3]["items"] = [_fed("B" * (characters - 6 * 199))]
    made["conversions"] = []


def _items_too_long_together(made: dict[str, Any]) -> None:
    _items_with(made, 1200)


def _chinese_items_too_long_together(made: dict[str, Any]) -> None:
    sections = made["sections"]
    sections[1]["items"], sections[1]["notes"] = [], _NOTE
    sections[2]["items"] = [_cna("台" * 250), _cna("灣" * 249)]
    made["conversions"] = []


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (_passage_elsewhere, "相關標的 item 1: its passage is not in the text of s2"),
        (_wrong_language, "相關標的 item 1 is not in the language of s2 (zh-TW)"),
        (_unknown_word, "exposure words not in the vocabulary: crypto"),
        (_unlisted_target, "targets must be one or more of [1, 2, 3, 4, 5]"),
        (_unlisted_market, "markets must be one or more of"),
        (
            _unconverted,
            "影響股市證據 item 1 still writes a quantity with 萬, 億, 兆 or 碼",
        ),
        (
            _dots_inside_quote,
            "事件發生 item 1 ends with its full stop inside the quotation marks",
        ),
        # The full stop is moved, and the other checks still read the item.
        (
            _stop_moved_passage_elsewhere,
            "事件發生 item 1: its passage is not in the text of s1",
        ),
        # The format's length ceilings (spec SC-007).
        (_twelve_items, "the record has 12 items; at most 11"),
        (_seven_in_one_section, "事件發生 has 7 items; at most 6"),
        (
            _items_too_long_together,
            "the items have 1200 characters together; at most 1199",
        ),
        (
            _chinese_items_too_long_together,
            "the items from Chinese sources have 499 characters together; at most 498",
        ),
        (_long_title, "the title has 64 characters; at most 63"),
        (_four_targets, "the record has 4 targets; at most 3"),
        (_six_exposure_words, "the record has 6 exposure words; at most 5"),
        (_nine_tickers, "the record has 9 tickers; at most 8"),
        (
            _seventeen_keyword_groups,
            "the record has 17 keyword groups; at most 16",
        ),
        (
            _long_keyword_names,
            "the keyword groups have 196 characters together; at most 195",
        ),
        # A reason there is nothing to write, beside items, says two things.
        (
            _no_material_beside_items,
            "no_material gives a reason while the record has items",
        ),
    ],
)
def test_a_record_that_breaks_a_rule_every_time_is_not_written(
    tmp_path: Path, change: Any, reason: str
) -> None:
    told: list[str] = []
    program = Program([record(change)] * ATTEMPTS)

    outcome = _make(tmp_path, program, told=told)

    assert outcome.kind == "refused"
    assert not list(tmp_path.iterdir())
    assert sum(reason in line for line in told) == ATTEMPTS
    # Asked again with the reasons, as many times as it may be.
    assert len(program.asked) == ATTEMPTS == 3
    assert reason in program.asked[1][1] and "<earlier_record>" in program.asked[1][1]
    assert reason in program.asked[2][1]


def test_a_record_refused_twice_is_written_on_the_third_ask(tmp_path: Path) -> None:
    program = Program([record(_unknown_word), record(_unknown_word), record()])

    assert _make(tmp_path, program).kind == "written"
    assert len(program.asked) == 3


def test_a_name_such_as_兆豐金_is_not_a_quantity(tmp_path: Path) -> None:
    def name(made: dict[str, Any]) -> None:
        made["sections"][2]["items"].append(
            {"text": "兆豐金也走高。", "source": "s2", "passage": "兆豐金也走高"}
        )

    assert _make(tmp_path, Program([record(name)])).kind == "written"


def test_a_quotation_with_its_full_stop_outside_is_written(tmp_path: Path) -> None:
    def quoted(made: dict[str, Any]) -> None:
        made["sections"][0]["items"][0]["text"] = (
            'The Fed: "The Federal Reserve kept its benchmark rate at 3.75% to 4% on '
            'Wednesday".'
        )
        made["sections"][2]["items"][0]["text"] = "中央社：「台積電上漲3%」。"

    outcome = _make(tmp_path, Program([record(quoted)]))

    assert outcome.path is not None
    text = outcome.path.read_text(encoding="utf-8")
    assert 'on Wednesday". [s1]\n' in text and "「台積電上漲3%」。[s2]\n" in text


@pytest.mark.parametrize(
    ("section", "written_as", "in_file"),
    [
        (
            0,
            'The Fed: "The Federal Reserve kept its benchmark rate at 3.75% to 4% on '
            'Wednesday."',
            'on Wednesday". [s1]\n',
        ),
        (
            0,
            "The Fed: “The Federal Reserve kept its benchmark rate at 3.75% to 4% on "
            "Wednesday.”",
            "on Wednesday”. [s1]\n",
        ),
        (2, "中央社：「台積電上漲3%。」", "- 中央社：「台積電上漲3%」。[s2]\n"),
        # Two quotations: only the full stop that ends the item moves.
        (
            0,
            'The Fed: "The Federal Reserve kept its benchmark rate at 3.75% to 4% on '
            'Wednesday."; "Officials said further increases may be needed if inflation '
            'stays high."',
            'on Wednesday."; "Officials said further increases may be needed if inflation '
            'stays high". [s1]\n',
        ),
    ],
    ids=["straight quote", "curly quote", "「」", "two quotations"],
)
def test_a_full_stop_inside_the_closing_quotation_mark_is_moved_without_asking_again(
    tmp_path: Path, section: int, written_as: str, in_file: str
) -> None:
    def quoted(made: dict[str, Any]) -> None:
        made["sections"][section]["items"][0]["text"] = written_as

    program = Program([record(quoted)])

    outcome = _make(tmp_path, program)

    assert outcome.path is not None and len(program.asked) == 1
    assert in_file in outcome.path.read_text(encoding="utf-8")


def test_a_record_over_a_ceiling_is_told_once_to_cut_to_the_usual_length(
    tmp_path: Path,
) -> None:
    program = Program([record(_items_too_long_together), record()])

    assert _make(tmp_path, program).kind == "written"

    again = program.asked[1][1]
    assert again.count(TRIM) == 1 and "at most 1199" in again


def test_a_record_at_every_ceiling_is_written(tmp_path: Path) -> None:
    def at_the_ceilings(made: dict[str, Any]) -> None:
        # 1,199 characters of items, 498 of them from a Chinese source; 6 items in a section of
        # at most 6; 63 characters of title; 5 exposure words; 16 keyword groups of 195
        # characters.
        _items_with(made, 701)
        made["sections"][0]["items"] = [_fed("A" * 100)] * 6
        made["sections"][3]["items"] = [_fed("B" * 101)]
        made["sections"][2]["items"] = [_cna("台" * 249), _cna("灣" * 249)]
        made["title"] = "A" * 63
        made["exposure"] = list(read_rules().exposure[:5])
        made["keyword_groups"] = [["A" * 15]] + [
            [f"B{number:02d}"] * 4 for number in range(15)
        ]

    program = Program([record(at_the_ceilings)])

    outcome = _make(tmp_path, program)

    assert outcome.kind == "written" and len(program.asked) == 1


def test_one_long_item_is_not_refused_when_the_file_is_within_its_ceilings(
    tmp_path: Path,
) -> None:
    def long_quotation(made: dict[str, Any]) -> None:
        # 353 characters, the length of the item that left the run of 2026-12-04 without a file.
        made["sections"][0]["items"] = [_fed("A" * 353)]

    program = Program([record(long_quotation)])

    assert _make(tmp_path, program).kind == "written" and len(program.asked) == 1


def test_an_event_with_nothing_on_the_targets_is_not_written(tmp_path: Path) -> None:
    def nothing(made: dict[str, Any]) -> None:
        made["no_material"] = "The page is about farm trade rules only."
        for section in made["sections"]:
            section["items"] = []

    program = Program([record(nothing)])

    outcome = _make(tmp_path, program)

    assert outcome.kind == "no material"
    assert outcome.detail == "The page is about farm trade rules only."
    assert not list(tmp_path.iterdir()) and len(program.asked) == 1


def test_the_agent_is_given_the_examples_the_publishers_and_each_pages_author(
    tmp_path: Path,
) -> None:
    program = Program([record()])
    built = replace(
        maker(tmp_path, program),
        examples=("one\n", "two\n"),
        publishers=("中央社", "CNBC"),
    )

    asyncio.run(make(built, pages=(replace(FED, author="Reuters"), CNA)))

    system_prompt, question, _ = program.asked[0]
    assert (
        "<examples>\n<example>\none\n\n</example>\n<example>\ntwo\n\n</example>\n</examples>"
        in system_prompt
    )
    assert "<publishers>\n中央社\nCNBC\n</publishers>" in system_prompt
    assert 'published="2026-11-24" author="Reuters">\n' in question
    # CNA's page gives no author, so its tag has none.
    assert 'site="中央社" published="unknown">\n' in question


def test_the_agent_is_given_each_markets_close_for_event_time(tmp_path: Path) -> None:
    program = Program([record()])

    _make(tmp_path, program)

    system_prompt = program.asked[0][0]
    assert "<markets>\nUS 美股: closes 16:00 America/New_York\n" in system_prompt
    assert "TW 台股: closes 13:30 Asia/Taipei\n</markets>" in system_prompt


def test_the_agent_is_not_given_the_market_section_it_does_not_write(
    tmp_path: Path,
) -> None:
    program = Program([record()])

    _make(tmp_path, program)

    system_prompt = program.asked[0][0]
    # The format's section 7 is left out; section 6 and the key table's event_time stay.
    assert "## 六、" in system_prompt and "`event_time`" in system_prompt
    assert "## 七、" not in system_prompt and "當日與之後的行情" not in system_prompt


def test_a_record_refused_once_is_written_when_asked_again(tmp_path: Path) -> None:
    program = Program([record(_unknown_word), record()])

    assert _make(tmp_path, program).kind == "written"
    assert len(program.asked) == 2


def test_a_failed_run_refuses_the_event_and_names_why(tmp_path: Path) -> None:
    program = Program([ProgramError("Claude Code exited with code 1")])

    outcome = _make(tmp_path, program)

    assert (outcome.kind, outcome.detail) == (
        "refused",
        "the writing: Claude Code exited with code 1",
    )


def test_a_run_stopped_part_way_leaves_no_half_file_and_resumes_without_doubles(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "truth"
    conversions = tmp_path / "number_conversions.md"
    conversions.write_text("", encoding="utf-8")
    other = "https://www.federalreserve.gov/newsevents/b.htm"
    second = (replace(FED, asked=other, url=other),)

    def stop(input_text: str) -> dict[str, Any]:
        raise KeyboardInterrupt

    first_run = maker(folder, Program([record(), stop]), conversions=conversions)

    async def run_both() -> None:
        await make(first_run)
        await make(first_run, second, "The Fed again")

    with pytest.raises(KeyboardInterrupt):
        asyncio.run(run_both())
    written = sorted(path.name for path in folder.iterdir())
    assert written == ["2026-11-24-fed-holds-taiex-rises.md"]
    assert not list(folder.glob(f"*{PART_SUFFIX}"))
    rows_after_first = conversions.read_text(encoding="utf-8")

    again = maker(folder, Program([]), conversions=conversions)
    again.existing = folder_events(folder, None)
    outcome = asyncio.run(make(again))

    assert (outcome.kind, outcome.detail) == (
        "unchanged",
        "the folder has it: 2026-11-24-fed-holds-taiex-rises.md",
    )
    assert conversions.read_text(encoding="utf-8") == rows_after_first
    assert rows_after_first.count("新台幣1兆2129.57億元") == 1


def test_an_event_the_folder_has_under_other_pages_is_not_written_again(
    tmp_path: Path,
) -> None:
    held = tmp_path / "2026-11-24-taiex-surges.md"
    held.write_text(
        "---\ntitle: 加權指數大漲\nsources:\n  - id: s1\n    url: https://other.example/a\n---\n",
        encoding="utf-8",
    )
    (tmp_path / "2026-11-23-other-day.md").write_text(
        "---\ntitle: 前一天的事\nsources: []\n---\n", encoding="utf-8"
    )
    program = Program([record(lambda made: made.update(same_as=held.name))])
    built = maker(tmp_path, program)
    built.existing = folder_events(tmp_path, None)

    outcome = asyncio.run(make(built))

    assert (outcome.kind, outcome.detail) == (
        "unchanged",
        "the folder has it: 2026-11-24-taiex-surges.md",
    )
    _, question, schema = program.asked[0]
    # Only the files of the event's date are listed, and only they can be named.
    assert "2026-11-24-taiex-surges.md  加權指數大漲" in question
    assert "前一天的事" not in question
    assert schema["properties"]["same_as"]["enum"] == [held.name, None]
    assert len(program.asked) == 1


def test_a_taken_name_gets_a_number(tmp_path: Path) -> None:
    (tmp_path / "2026-11-24-fed-holds-taiex-rises.md").write_text("x", encoding="utf-8")

    outcome = _make(tmp_path, Program([record()]))

    assert outcome.path == tmp_path / "2026-11-24-fed-holds-taiex-rises-2.md"


def test_an_event_outside_the_asked_dates_is_not_written(tmp_path: Path) -> None:
    def later(made: dict[str, Any]) -> None:
        made["event_date"] = "2026-11-27"

    outcome = _make(tmp_path, Program([record(later)] * ATTEMPTS))

    assert outcome.kind == "refused"
    assert not list(tmp_path.iterdir())
