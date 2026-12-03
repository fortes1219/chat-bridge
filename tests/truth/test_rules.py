"""The rules read from the docs that describe a truth file."""

import pytest

from chat_bridge.truth.record import record_schema
from chat_bridge.truth.rules import FORMAT_FILE, RulesError, read_rules, rules_from

MARKETS = ("US", "TW")


def test_the_docs_give_the_targets_sections_values_and_words() -> None:
    rules = read_rules()

    assert sorted(rules.targets) == [1, 2, 3, 4, 5]
    assert rules.targets[5] == "這波下跌是否有權威說法指出股市回到正常趨勢。"
    assert rules.headings == ("事件發生", "影響股市證據", "相關標的", "後續與不同說法")
    assert rules.optional == frozenset({"後續與不同說法"})
    assert rules.significance == ("key", "supporting", "background")
    assert len(rules.exposure) == 20 and "ai_debt_credit" in rules.exposure
    assert set(rules.markets) == {"US", "TW"}


def test_the_format_gives_the_length_ceilings_and_the_agent_sees_them() -> None:
    rules = read_rules()
    limits = rules.limits

    assert (limits.title_chars, limits.targets, limits.exposure, limits.tickers) == (
        63,
        3,
        5,
        8,
    )
    assert (limits.keyword_groups, limits.keyword_chars) == (16, 195)
    assert (limits.items, limits.item_chars, limits.item_chars_zh) == (11, 1199, 498)
    assert limits.sources == 3
    assert limits.per_section == {
        "事件發生": 6,
        "影響股市證據": 9,
        "相關標的": 10,
        "後續與不同說法": 6,
    }
    assert "### 長度上限" in rules.format_text


def test_the_record_schema_holds_the_agent_to_the_rules() -> None:
    schema = record_schema(read_rules(), ["s1", "s2"], [])
    properties = schema["properties"]

    assert schema["additionalProperties"] is False
    assert schema["required"] == list(properties)
    assert properties["targets"]["items"]["enum"] == [1, 2, 3, 4, 5]
    assert len(properties["exposure"]["items"]["enum"]) == 20
    section = properties["sections"]["items"]["properties"]
    assert section["heading"]["enum"][0] == "事件發生"
    assert section["items"]["items"]["properties"]["source"]["enum"] == ["s1", "s2"]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda text: text.replace("| `tickers` |", "| `ticker_list` |"),
            "ticker_list",
        ),
        (
            lambda text: text.replace("採集目標（`targets`）：", "採集目標："),
            "collection targets",
        ),
        (lambda text: text.replace("`## 事件發生`", "事件發生"), "the sections"),
        (
            lambda text: text.replace("| `items`：", "| 每檔："),
            "no table of length ceilings",
        ),
        (
            lambda text: text.replace("| `## 相關標的` | 10 |", "| 相關標的 | 10 |"),
            "table of length ceilings lacks: ## 相關標的",
        ),
        (
            lambda text: text.replace(
                "`item_chars`：全部條目的字數合計 | 1199",
                "`item_chars`：x | 很多",
            ),
            "not a whole number",
        ),
    ],
    ids=[
        "another key",
        "no targets",
        "no headings",
        "no ceilings",
        "a section without its ceiling",
        "a ceiling that is not a number",
    ],
)
def test_a_format_the_program_cannot_follow_stops_it(
    change: object, message: str
) -> None:
    text = FORMAT_FILE.read_text(encoding="utf-8")
    vocabulary = read_rules().vocabulary_text

    with pytest.raises(RulesError, match=message):
        rules_from(change(text), vocabulary, MARKETS)  # type: ignore[operator]


def test_a_vocabulary_with_no_words_stops_it() -> None:
    text = FORMAT_FILE.read_text(encoding="utf-8")

    with pytest.raises(RulesError, match="exposure words"):
        rules_from(text, "# exposure 詞表\n\nNo list here.\n", MARKETS)
