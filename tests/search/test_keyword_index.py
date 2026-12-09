"""The keyword side's BM25 ranks and their merge with the vector side, without a database."""

from datetime import date

import pytest

from chat_bridge.search.keyword_index import (
    IndexedEntry,
    IndexKey,
    KeywordIndex,
    LatestIndex,
)
from chat_bridge.search.service import fuse
from chat_bridge.tokenizer import SearchTokenizer, build_tokenizer

SECTION = "section"
TABLE = "table"


@pytest.fixture(scope="module")
def tokenizer() -> SearchTokenizer:
    return build_tokenizer([])


def entry(
    entry_id: int,
    section_id: int,
    content: str,
    source: str = SECTION,
    event_date: date | None = date(2026, 11, 1),
) -> IndexedEntry:
    return IndexedEntry(entry_id, section_id, source, content, event_date)


def test_a_rare_word_outweighs_a_common_one_repeated(
    tokenizer: SearchTokenizer,
) -> None:
    common = " ".join(["market"] * 6)
    index = KeywordIndex(
        [
            entry(1, 1, f"{common} report"),
            entry(2, 2, "market bond"),
            entry(3, 3, "market rally"),
            entry(4, 4, "market close"),
        ],
        tokenizer,
    )

    ranks = index.ranks(["market", "bond"], None, 20)

    assert ranks[2] == 1
    assert ranks[1] > 1


def test_an_entry_without_any_of_the_words_is_no_candidate(
    tokenizer: SearchTokenizer,
) -> None:
    index = KeywordIndex([entry(1, 1, "alpha"), entry(2, 2, "beta")], tokenizer)

    assert index.ranks(["alpha"], None, 20) == {1: 1}
    assert index.ranks(["gamma"], None, 20) == {}


def test_equal_scores_keep_the_lower_section_first_whatever_the_entry_order(
    tokenizer: SearchTokenizer,
) -> None:
    index = KeywordIndex(
        [entry(1, 5, "bond issue"), entry(2, 3, "bond issue")], tokenizer
    )

    assert index.ranks(["bond"], None, 2) == {3: 1, 5: 1}
    assert index.ranks(["bond"], None, 1) == {3: 1}


def test_a_dated_search_leaves_out_later_and_undated_files(
    tokenizer: SearchTokenizer,
) -> None:
    index = KeywordIndex(
        [
            entry(1, 1, "bond", event_date=date(2026, 10, 1)),
            entry(2, 2, "bond", event_date=date(2026, 12, 1)),
            entry(3, 3, "bond", event_date=None),
        ],
        tokenizer,
    )

    assert index.ranks(["bond"], date(2026, 11, 1), 20) == {1: 1}
    assert index.ranks(["bond"], None, 20).keys() == {1, 2, 3}


def test_a_table_ranks_below_text_with_the_same_words(
    tokenizer: SearchTokenizer,
) -> None:
    index = KeywordIndex(
        [entry(1, 1, "bond yield", source=TABLE), entry(2, 2, "bond yield")],
        tokenizer,
    )

    assert index.ranks(["bond", "yield"], None, 20) == {2: 1, 1: 2}


def test_the_index_is_kept_until_the_entries_change(
    tokenizer: SearchTokenizer,
) -> None:
    latest = LatestIndex()
    key = IndexKey(entries=2, last_entry_id=2, user_words_digest="words")
    index = KeywordIndex([entry(1, 1, "alpha"), entry(2, 2, "beta")], tokenizer)

    assert latest.get(key) is None
    assert latest.keep(key, index) is index
    assert latest.get(key) is index
    assert latest.get(IndexKey(3, 3, "words")) is None
    assert latest.get(IndexKey(2, 2, "other words")) is None


def test_the_merge_sums_both_ranks_and_breaks_ties_by_section() -> None:
    merged = fuse({1: 1, 2: 2, 5: 3}, {2: 1, 3: 2, 4: 3}, 10)

    assert [ranked.id for ranked in merged] == [2, 1, 3, 4, 5]
    assert merged[0].vector_rank == 2 and merged[0].keyword_rank == 1
    assert [ranked.id for ranked in fuse({1: 1, 2: 2}, {2: 1}, 1)] == [2]
