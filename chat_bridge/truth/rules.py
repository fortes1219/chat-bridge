"""The rules a truth file is made by, read from the docs that describe it.

`docs/truth_format.md` gives the collection targets (the numbered list after the paragraph that
names `targets`), the sections (its numbered list of `## …` headings, 「（可省）」 marking one that
may be left out), the front matter keys and the significance values (its table of keys), and the
length ceilings (the table whose rows start with `items`, the other ceilings and each section);
`docs/exposure_vocabulary.md` gives the exposure words (each `- `word`：…` line); the markets
come from `data/market_series.json`. Changing them changes what is collected. The front matter
keys are the program's: `ingest` and the chat's price lookup read them, so a format that lists
another key stops the command.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from markdown_it import MarkdownIt
from markdown_it.token import Token

from chat_bridge.config import PROJECT_ROOT
from chat_bridge.errors import LocalSetupError
from chat_bridge.price_history.markets import market_series

FORMAT_FILE = PROJECT_ROOT / "docs" / "truth_format.md"
VOCABULARY_FILE = PROJECT_ROOT / "docs" / "exposure_vocabulary.md"
# The keys the program writes, in the order the sample files have them.
KEYS = (
    "title",
    "event_date",
    "event_time",
    "targets",
    "markets",
    "tickers",
    "exposure",
    "significance",
    "keyword_groups",
    "sources",
)
OPTIONAL_MARK = "（可省）"

_PARSER = MarkdownIt("commonmark").enable("table")
# Section 7 is about the market section new files do not have and how the chat looks prices up;
# the agent writes nothing from it, so the format it is given leaves it out.
_PRICES_SECTION = re.compile(r"^## 七、.*?(?=^## |\Z)", re.MULTILINE | re.DOTALL)
_CODE = re.compile(r"`([^`]+)`")
_LEADING_CODE = re.compile(r"^`([^`]+)`")
_HEADING_ITEM = re.compile(r"^`## ([^`]+)`(（可省）)?")
_WORD_ITEM = re.compile(r"^`([^`]+)`：")
# The rows of the table of length ceilings other than the sections'. The table is the one with an
# `items` row.
CEILINGS = (
    "title_chars",
    "sources",
    "targets",
    "exposure",
    "tickers",
    "keyword_groups",
    "keyword_chars",
    "items",
    "item_chars",
    "item_chars_zh",
)
_TABLE_MARK = "items"
_SECTION_ROW = "## "


class RulesError(LocalSetupError):
    """A doc the rules are read from is missing or gives no rule it should. The message says
    which."""


def is_chinese(lang: str) -> bool:
    """Whether a source's language tag is Chinese (`zh`, `zh-TW`, …)."""
    return lang.lower().startswith("zh")


@dataclass(frozen=True)
class Limits:
    """The most a file may hold: the title's characters; the pages it cites, which is also how
    many pages `collect` keeps for an event; targets, exposure words and tickers; the keyword
    groups and their names' characters together; items; the characters of all items together,
    and of the items from Chinese sources among them; and items in each section. One item's
    length is not held: the agent counts characters badly, and an item a few characters over
    would cost the whole event."""

    title_chars: int
    sources: int
    targets: int
    exposure: int
    tickers: int
    keyword_groups: int
    keyword_chars: int
    items: int
    item_chars: int
    item_chars_zh: int
    per_section: dict[str, int]


@dataclass(frozen=True)
class Rules:
    # The format as the agent is given it: without section 7.
    format_text: str
    vocabulary_text: str
    # Each target's number and words.
    targets: dict[int, str]
    # The sections in order, and those that may be left out.
    headings: tuple[str, ...]
    optional: frozenset[str]
    significance: tuple[str, ...]
    exposure: tuple[str, ...]
    markets: tuple[str, ...]
    limits: Limits


def _inline_after(tokens: list[Token], index: int) -> str:
    """The text of the inline token that follows an opening token."""
    return tokens[index + 1].content if index + 1 < len(tokens) else ""


def _list_items(tokens: list[Token], start: int) -> list[str]:
    """The first-level items of the list that opens at `start`."""
    depth = 0
    items: list[str] = []
    for index in range(start, len(tokens)):
        token = tokens[index]
        if token.type in ("ordered_list_open", "bullet_list_open"):
            depth += 1
        elif token.type in ("ordered_list_close", "bullet_list_close"):
            depth -= 1
            if depth == 0:
                break
        elif token.type == "paragraph_open" and depth == 1:
            items.append(_inline_after(tokens, index))
    return items


def _targets(tokens: list[Token]) -> dict[int, str]:
    """The numbered list after the paragraph that names `targets`."""
    after_paragraph = False
    for index, token in enumerate(tokens):
        if token.type == "paragraph_open" and token.level == 0:
            after_paragraph = "`targets`" in _inline_after(tokens, index)
        elif token.type == "ordered_list_open" and after_paragraph:
            first = int(token.attrGet("start") or 1)
            items = _list_items(tokens, index)
            return {first + number: text for number, text in enumerate(items)}
    return {}


def _headings(tokens: list[Token]) -> tuple[tuple[str, ...], frozenset[str]]:
    """The numbered list whose items are `## …` headings."""
    for index, token in enumerate(tokens):
        if token.type != "ordered_list_open":
            continue
        found = [_HEADING_ITEM.match(item) for item in _list_items(tokens, index)]
        if found and all(found):
            names = tuple(match.group(1) for match in found if match)
            optional = frozenset(
                match.group(1) for match in found if match and match.group(2)
            )
            return names, optional
    return (), frozenset()


def _tables(tokens: list[Token]) -> list[list[list[str]]]:
    """Each table's body: its rows, each row its cells' text."""
    tables: list[list[list[str]]] = []
    in_body = False
    for index, token in enumerate(tokens):
        if token.type == "tbody_open":
            tables.append([])
            in_body = True
        elif token.type == "tbody_close":
            in_body = False
        elif in_body and token.type == "tr_open":
            tables[-1].append([])
        elif in_body and token.type == "td_open":
            tables[-1][-1].append(_inline_after(tokens, index).strip())
    return tables


def _key_rows(tables: list[list[list[str]]]) -> dict[str, str]:
    """The table of keys, the first whose rows are a key in code and its meaning: each row's key
    and its second cell."""
    for table in tables:
        rows = {
            key.group(1): row[1]
            for row in table
            if len(row) >= 2 and (key := _CODE.fullmatch(row[0]))
        }
        if rows:
            return rows
    return {}


def _limits(tables: list[list[list[str]]], headings: tuple[str, ...]) -> Limits:
    """The table of length ceilings: the one with an `items` row. Each row starts with its
    ceiling's name or its section's heading in code; its second cell is the number. Raises
    RulesError when the table, a ceiling or a section is missing or a number is not one."""
    for table in tables:
        rows: dict[str, str] = {}
        for row in table:
            name = _LEADING_CODE.match(row[0]) if row else None
            if name and len(row) >= 2:
                rows[name.group(1)] = row[1]
        if _TABLE_MARK not in rows:
            continue
        wanted = [*CEILINGS, *(_SECTION_ROW + heading for heading in headings)]
        missing = [name for name in wanted if name not in rows]
        if missing:
            raise RulesError(
                f"{FORMAT_FILE.name}'s table of length ceilings lacks: {', '.join(missing)}"
            )
        try:
            numbers = {name: int(rows[name]) for name in wanted}
        except ValueError as error:
            raise RulesError(
                f"{FORMAT_FILE.name}'s table of length ceilings has a value that is not a "
                f"whole number: {error}"
            ) from error
        return Limits(
            title_chars=numbers["title_chars"],
            sources=numbers["sources"],
            targets=numbers["targets"],
            exposure=numbers["exposure"],
            tickers=numbers["tickers"],
            keyword_groups=numbers["keyword_groups"],
            keyword_chars=numbers["keyword_chars"],
            items=numbers["items"],
            item_chars=numbers["item_chars"],
            item_chars_zh=numbers["item_chars_zh"],
            per_section={
                heading: numbers[_SECTION_ROW + heading] for heading in headings
            },
        )
    raise RulesError(f"{FORMAT_FILE.name} gives no table of length ceilings")


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        raise RulesError(f"{path.name}: {error}") from error


def rules_from(
    format_text: str, vocabulary_text: str, markets: tuple[str, ...]
) -> Rules:
    """The rules in the two docs' texts. Raises RulesError."""
    tokens = _PARSER.parse(format_text)
    targets = _targets(tokens)
    headings, optional = _headings(tokens)
    tables = _tables(tokens)
    rows = _key_rows(tables)
    missing = [
        what
        for what, found in (
            ("the collection targets", targets),
            ("the sections", headings),
            ("the table of keys", rows),
        )
        if not found
    ]
    if missing:
        raise RulesError(f"{FORMAT_FILE.name} gives none of: {', '.join(missing)}")
    if set(rows) != set(KEYS):
        other = sorted(set(rows) ^ set(KEYS))
        raise RulesError(
            f"{FORMAT_FILE.name} lists keys this program does not write, or lacks keys it "
            f"writes: {', '.join(other)}"
        )
    significance = tuple(_CODE.findall(rows["significance"]))
    words = _words(_PARSER.parse(vocabulary_text))
    if not significance or not words or not markets:
        raise RulesError(
            "no significance values, exposure words or markets were found in "
            f"{FORMAT_FILE.name}, {VOCABULARY_FILE.name} and the markets file"
        )
    return Rules(
        _PRICES_SECTION.sub("", format_text).rstrip("\n") + "\n",
        vocabulary_text,
        targets,
        headings,
        optional,
        significance,
        words,
        markets,
        _limits(tables, headings),
    )


def _words(tokens: list[Token]) -> tuple[str, ...]:
    """The words of the first bulleted list whose items start with `word`："""
    for index, token in enumerate(tokens):
        if token.type != "bullet_list_open":
            continue
        found = [_WORD_ITEM.match(item) for item in _list_items(tokens, index)]
        if found and all(found):
            return tuple(match.group(1) for match in found if match)
    return ()


@cache
def read_rules() -> Rules:
    """The rules, read once. Raises RulesError, and the markets file's error."""
    markets = tuple(market.code for market in market_series().markets)
    return rules_from(_read(FORMAT_FILE), _read(VOCABULARY_FILE), markets)
