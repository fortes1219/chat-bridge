"""How a question becomes the words it is searched by, and how the dictionary download is checked."""

import urllib.request
from pathlib import Path
from typing import Any

import pytest

from chat_bridge.config import LOCAL_DATA_ENV
from chat_bridge.synonyms import Synonyms, load_synonyms
from chat_bridge.tokenizer import (
    DICTIONARY_SIZE,
    DictionaryError,
    SearchTokenizer,
    build_tokenizer,
    ensure_dictionary,
    index_words,
    query_terms,
)
from tests.utils import TRUTH_DIR

# Keyword names from the sample data that the questions below use.
KEYWORD_NAMES = ("AI", "台積電", "法說會", "費半")


@pytest.fixture(scope="module")
def synonyms() -> Synonyms:
    return load_synonyms()


@pytest.fixture(scope="module")
def tokenizer(synonyms: Synonyms) -> SearchTokenizer:
    return build_tokenizer([*KEYWORD_NAMES, *synonyms.names()])


# ---------------------------------------------------------------- Query terms


def test_english_user_word_matches_only_a_whole_word(
    tokenizer: SearchTokenizer,
) -> None:
    assert "ai" not in query_terms(tokenizer, "Did the Fed raise rates?")
    assert "ai" in query_terms(tokenizer, "Is AI spending a bubble?")


def test_english_stop_words_are_dropped(tokenizer: SearchTokenizer) -> None:
    terms = set(query_terms(tokenizer, "Who won the Super Bowl?"))

    assert terms.isdisjoint({"who", "the"})
    assert {"won", "super", "bowl"} <= terms


def test_a_word_no_file_has_still_brings_its_parts(
    tokenizer: SearchTokenizer,
) -> None:
    # No sample file has the word for rate policy; its two parts, rate and policy, are in many.
    terms = query_terms(tokenizer, "近期有哪些利率政策事件")

    assert {"利率", "政策", "利率政策"} <= set(terms)


def test_the_question_cut_finds_the_words_the_index_holds(
    tokenizer: SearchTokenizer,
) -> None:
    stored = set(index_words(tokenizer, "央行調整利率政策，台積電法說會說了什麼"))

    assert {"利率", "政策", "台積電", "法說會"} <= stored
    assert {"利率", "政策", "台積電", "法說會"} <= set(
        query_terms(tokenizer, "台積電法說會與利率政策")
    )


def test_question_words_come_before_their_synonyms_each_once(
    tokenizer: SearchTokenizer, synonyms: Synonyms
) -> None:
    question = "費半"
    terms = query_terms(tokenizer, question, synonyms.expand(question))

    assert terms[0] == "費半"
    assert {"費城半導體指數", "sox"} <= set(terms)
    assert len(terms) == len(set(terms))


def test_a_question_without_searchable_words_has_no_terms(
    tokenizer: SearchTokenizer,
) -> None:
    assert query_terms(tokenizer, "？？ !!") == []
    # Single characters, which nearly every file has, are not searched by.
    assert query_terms(tokenizer, "是誰做") == []


@pytest.fixture(scope="module")
def sample_words(tokenizer: SearchTokenizer) -> set[str]:
    """Every word of the sample files, front matter and tables included: more than is stored."""
    return {
        word
        for path in sorted(TRUTH_DIR.glob("*.md"))
        for word in index_words(tokenizer, path.read_text(encoding="utf-8"))
    }


@pytest.mark.parametrize("question", ["世界盃冠軍是誰", "起司蛋糕怎麼做"])
def test_a_question_the_data_does_not_cover_has_no_word_of_it(
    tokenizer: SearchTokenizer, sample_words: set[str], question: str
) -> None:
    terms = query_terms(tokenizer, question)

    assert terms
    assert sample_words.isdisjoint(terms)


# ------------------------------------------------------------ Dictionary download


class FakeResponse:
    """Stands in for urlopen's response; records how many bytes were asked for."""

    def __init__(self, data: bytes) -> None:
        self.data = data
        self.asked: int | None = None

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self, size: int) -> bytes:
        self.asked = size
        return self.data[:size]


@pytest.fixture
def empty_local_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv(LOCAL_DATA_ENV, str(tmp_path))
    return tmp_path


def serve(monkeypatch: pytest.MonkeyPatch, response: Any) -> None:
    def urlopen(*_: object, **__: object) -> Any:
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)


def assert_nothing_saved(folder: Path) -> None:
    assert list((folder / "jieba").iterdir()) == []


def test_a_larger_download_is_refused_after_one_byte_past_the_pinned_size(
    empty_local_data: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    response = FakeResponse(b"x" * (DICTIONARY_SIZE + 100))
    serve(monkeypatch, response)

    with pytest.raises(DictionaryError, match="larger than the pinned file"):
        ensure_dictionary()

    assert response.asked == DICTIONARY_SIZE + 1
    assert_nothing_saved(empty_local_data)


def test_a_download_with_other_content_is_refused(
    empty_local_data: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve(monkeypatch, FakeResponse(b"x" * DICTIONARY_SIZE))

    with pytest.raises(DictionaryError, match="does not match the pinned file"):
        ensure_dictionary()

    assert_nothing_saved(empty_local_data)


def test_a_failed_download_is_reported_without_a_fallback(
    empty_local_data: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve(monkeypatch, OSError("network is unreachable"))

    with pytest.raises(DictionaryError, match="Could not download"):
        ensure_dictionary()

    assert_nothing_saved(empty_local_data)
