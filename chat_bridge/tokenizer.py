"""jieba tokenization shared by indexing and searching.

The index side follows MaxKB: jieba's full mode splits the text in Python and the words are
joined with spaces. A question is cut with jieba's search-engine mode, so a long word also
yields the shorter words the index holds. Indexing and searching use the same tokenizer,
including the same user words.
"""

import functools
import hashlib
import logging
import re
import urllib.request
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jieba

from chat_bridge.config import local_data_dir
from chat_bridge.errors import LocalSetupError

# The Traditional Chinese dictionary from the jieba repository, pinned to one commit.
# The file is checked by size and by its git blob hash, so a partial or changed file is refused.
DICTIONARY_URL = (
    "https://raw.githubusercontent.com/fxsjy/jieba/"
    "67fa2e36e72f69d9134b8a1037b83fbb070b9775/extra_dict/dict.txt.big"
)
DICTIONARY_SIZE = 8_583_143
DICTIONARY_BLOB_SHA1 = "8e3b88ebbc8c42af1f3157f54b7d001c243d672d"
DOWNLOAD_TIMEOUT_SECONDS = 120

# English stop words are dropped from a question. This is PostgreSQL's English stop-word list,
# the one its english text-search configuration uses (src/backend/snowball/stopwords/
# english.stop, from the Snowball project, unchanged since PostgreSQL commit 3f11971). It holds
# jieba's 32 stop words except "one", and also question words such as "who", "what" and "did".
ENGLISH_STOP_WORDS = frozenset(
    {
        "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your",
        "yours", "yourself", "yourselves", "he", "him", "his", "himself", "she", "her",
        "hers", "herself", "it", "its", "itself", "they", "them", "their", "theirs",
        "themselves", "what", "which", "who", "whom", "this", "that", "these", "those",
        "am", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
        "having", "do", "does", "did", "doing", "a", "an", "the", "and", "but", "if",
        "or", "because", "as", "until", "while", "of", "at", "by", "for", "with",
        "about", "against", "between", "into", "through", "during", "before", "after",
        "above", "below", "to", "from", "up", "down", "in", "out", "on", "off", "over",
        "under", "again", "further", "then", "once", "here", "there", "when", "where",
        "why", "how", "all", "any", "both", "each", "few", "more", "most", "other",
        "some", "such", "no", "nor", "not", "only", "own", "same", "so", "than", "too",
        "very", "s", "t", "can", "will", "just", "don", "should", "now",
    }
)  # fmt: skip


class DictionaryError(LocalSetupError):
    """The Traditional Chinese dictionary could not be downloaded or failed its check."""


@dataclass(frozen=True)
class SearchTokenizer:
    jieba: Any
    user_words: tuple[str, ...]
    # Stored with the search vectors, so a search can tell whether they were built with the same words.
    user_words_digest: str


def _git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _is_expected_dictionary(data: bytes) -> bool:
    return len(data) == DICTIONARY_SIZE and _git_blob_sha1(data) == DICTIONARY_BLOB_SHA1


def ensure_dictionary() -> Path:
    """Return the checked dictionary file, downloading it on first use.

    A failed download raises DictionaryError. There is no fallback to jieba's default
    (Simplified Chinese) dictionary.
    """
    folder = local_data_dir() / "jieba"
    folder.mkdir(exist_ok=True)
    path = folder / "dict.txt.big"
    # The size is checked first, so a wrong file on disk is never read into memory.
    if (
        path.is_file()
        and path.stat().st_size == DICTIONARY_SIZE
        and _is_expected_dictionary(path.read_bytes())
    ):
        return path

    try:
        with urllib.request.urlopen(
            DICTIONARY_URL, timeout=DOWNLOAD_TIMEOUT_SECONDS
        ) as response:
            # One byte past the pinned size is enough to tell that a response is too large,
            # so a replaced source cannot fill memory.
            data: bytes = response.read(DICTIONARY_SIZE + 1)
    except OSError as error:
        raise DictionaryError(
            f"Could not download the Traditional Chinese dictionary from {DICTIONARY_URL}: {error}"
        ) from error
    if len(data) > DICTIONARY_SIZE:
        raise DictionaryError(
            f"The downloaded dictionary is larger than the pinned file ({DICTIONARY_SIZE} bytes)."
        )
    if not _is_expected_dictionary(data):
        raise DictionaryError(
            f"The downloaded dictionary does not match the pinned file "
            f"({len(data)} bytes, expected {DICTIONARY_SIZE})."
        )

    # Write next to the target, then rename, so a crash never leaves a half-written dictionary.
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(data)
    partial.replace(path)
    return path


def _usable_words(user_words: Iterable[str]) -> tuple[str, ...]:
    # jieba cuts text at whitespace before it looks words up, so a user word that contains
    # whitespace could never match and is left out.
    return tuple(
        sorted(
            {word for word in user_words if word and not any(c.isspace() for c in word)}
        )
    )


def user_words_digest(user_words: Iterable[str]) -> str:
    """The digest a tokenizer built from these words would have, without building it."""
    return hashlib.sha256("\n".join(_usable_words(user_words)).encode()).hexdigest()


def build_tokenizer(user_words: Iterable[str]) -> SearchTokenizer:
    """A jieba tokenizer on the Traditional Chinese dictionary plus the given user words.

    Loading the dictionary takes about a second, and a question searches several times, so a
    tokenizer is built once per dictionary and word set and kept for the process, as jieba keeps
    its own default tokenizer. It is never changed after it is built.
    """
    return _tokenizer(str(ensure_dictionary()), _usable_words(user_words))


# A few word sets at most: the knowledge base's, and the one an ingest is about to write.
@functools.lru_cache(maxsize=8)
def _tokenizer(dictionary: str, words: tuple[str, ...]) -> SearchTokenizer:
    jieba.setLogLevel(logging.WARNING)
    tokenizer = jieba.Tokenizer(dictionary=dictionary)
    # Keep jieba's prefix-dictionary cache next to the dictionary instead of the system temp folder.
    tokenizer.tmp_dir = str(Path(dictionary).parent)
    for word in words:
        tokenizer.add_word(word)

    return SearchTokenizer(
        jieba=tokenizer, user_words=words, user_words_digest=user_words_digest(words)
    )


def index_text(tokenizer: SearchTokenizer, text: str) -> str:
    """Return the words to index, joined by spaces. Full mode keeps every dictionary word it finds."""
    words: list[str] = tokenizer.jieba.lcut(text, cut_all=True)
    return " ".join(words)


def index_words(tokenizer: SearchTokenizer, text: str) -> list[str]:
    """The words a stored text is matched by, lowercased as the `simple` configuration stores them."""
    return index_text(tokenizer, text).lower().split()


def _searchable(word: str) -> bool:
    # A single character is dropped, as jieba drops it when it picks a text's keywords: one Han
    # character such as "is" or "make" is in nearly every file, and would turn a question the
    # data does not cover into a search that finds something.
    return (
        len(word) >= 2
        and any(character.isalnum() for character in word)
        and word not in ENGLISH_STOP_WORDS
    )


def query_terms(
    tokenizer: SearchTokenizer, text: str, synonyms: Sequence[str] = ()
) -> list[str]:
    """The words a question is searched by, lowercased, each once. Empty: nothing is searchable.

    The question and each synonym of its words are cut with search-engine mode, which yields a
    long word and the shorter dictionary words inside it, as full mode does for the index; a
    word no file has then still brings in its parts that files do have. HMM is off, as full mode
    has none. Single characters are dropped, so a name the dictionary cuts into single
    characters is found by the vector side only, unless the keyword groups or the synonyms
    hold it as a word.
    """
    terms = [
        word
        for piece in (text, *synonyms)
        for word in (
            raw.strip().lower()
            for raw in tokenizer.jieba.lcut_for_search(piece, HMM=False)
        )
        if _searchable(word)
    ]
    return list(dict.fromkeys(terms))


# The CJK Unified Ideographs block, U+4E00 to U+9FFF, the range MaxKB checks.
HAN_FIRST = chr(0x4E00)
HAN_LAST = chr(0x9FFF)


def mentions(lowered_text: str, word: str) -> bool:
    """Whether a lowercased text mentions a word.

    MaxKB checks this with a substring test, which is right for Chinese. An English word
    must match as a whole word here, or "AI" would be found inside "raise".
    """
    needle = word.lower()
    if not needle.isascii():
        return needle in lowered_text
    pattern = rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])"
    return re.search(pattern, lowered_text) is not None
