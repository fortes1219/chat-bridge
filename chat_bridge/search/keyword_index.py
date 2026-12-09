"""The keyword side of the search: BM25 over the stored search entries.

PostgreSQL's ts_rank_cd scores an entry by its own matches only (its manual, 12.3.3: "the ranking
functions do not use any global information"), so a word every file has weighs as much as a
rare one, and a word repeated keeps adding. BM25 weighs a word by how few entries hold it and
stops adding after a few repeats. The embedded PostgreSQL cannot load a BM25 extension, so the
score is computed here with bm25s. The variant is BM25L, which takes less off a long entry.

One index serves a process. It is built from every entry with the words ingest stores for it,
and built again when the entries change, because every word's weight depends on all of them.
Building it per question would cost the whole knowledge base each time.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

import bm25s
import numpy as np
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from chat_bridge.ingest.models import (
    SOURCE_RULES,
    Document,
    EntrySource,
    SearchEntry,
    Section,
)
from chat_bridge.tokenizer import SearchTokenizer, index_words

BM25_METHOD = "bm25l"

# The weights ts_rank_cd gave the entries' labels: {D, C, B, A} = {0.1, 0.2, 0.4, 1.0} (PostgreSQL
# manual, "Ranking Search Results"). Kept, so a table still ranks below text with the same words.
LABEL_FACTORS = {"A": 1.0, "B": 0.4, "C": 0.2, "D": 0.1}


@dataclass(frozen=True)
class IndexedEntry:
    id: int
    section_id: int
    source: str
    content: str
    # The event date of the entry's file; None when the file has none.
    event_date: date | None


@dataclass(frozen=True)
class IndexKey:
    """What the index was built from: when any of these changes, it is built again.

    Ingest deletes and inserts entries and never rewrites one's text, so the count and the
    highest id change with every write; the tokenizer's user words change the stored words."""

    entries: int
    last_entry_id: int | None
    user_words_digest: str


def _ranks(scores: dict[int, float]) -> dict[int, int]:
    """Section id -> rank, 1 the best; equal scores share a rank, as SQL's RANK() gives."""
    ranks: dict[int, int] = {}
    previous: float | None = None
    rank = 0
    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    for position, (section_id, score) in enumerate(ordered, start=1):
        if score != previous:
            rank, previous = position, score
        ranks[section_id] = rank
    return ranks


class KeywordIndex:
    def __init__(
        self, entries: Sequence[IndexedEntry], tokenizer: SearchTokenizer
    ) -> None:
        self._entries = tuple(entries)
        self._factors = np.array(
            [
                LABEL_FACTORS[SOURCE_RULES[EntrySource(entry.source)].weight]
                for entry in self._entries
            ]
        )
        words = [index_words(tokenizer, entry.content) for entry in self._entries]
        # Which entries hold each word: an entry without any of a question's words is not a
        # candidate, whatever score BM25L gives it.
        self._holders: dict[str, set[int]] = {}
        for position, entry_words in enumerate(words):
            for word in entry_words:
                self._holders.setdefault(word, set()).add(position)
        self._bm25 = bm25s.BM25(method=BM25_METHOD)
        if self._holders:
            self._bm25.index(words, show_progress=False)

    def _available(self, position: int, as_of: date | None) -> bool:
        if as_of is None:
            return True
        event_date = self._entries[position].event_date
        return event_date is not None and event_date <= as_of

    def ranks(
        self, terms: Sequence[str], as_of: date | None, candidates: int
    ) -> dict[int, int]:
        """Section id -> keyword rank, from the best `candidates` entries that hold a term.

        With `as_of`, only entries of files whose event happened on or before that day count.
        Equal scores are ordered by section id, then entry id, so the same data always gives
        the same list."""
        holders = set[int]().union(
            *(self._holders[term] for term in terms if term in self._holders)
        )
        if not holders:
            return {}
        ids = self._bm25.get_tokens_ids(list(terms))
        scores = self._bm25.get_scores_from_ids(ids)
        if self._bm25.nonoccurrence_array is not None:
            # BM25L gives every entry the score of each query word it lacks; taken off, the
            # scores are those of the words an entry holds.
            scores = scores - self._bm25.nonoccurrence_array[ids].sum()
        weighted = {
            position: float(scores[position]) * float(self._factors[position])
            for position in holders
            if self._available(position, as_of)
        }
        kept = sorted(
            weighted,
            key=lambda position: (
                -weighted[position],
                self._entries[position].section_id,
                self._entries[position].id,
            ),
        )[:candidates]
        best: dict[int, float] = {}
        for position in kept:
            section_id = self._entries[position].section_id
            best[section_id] = max(best.get(section_id, 0.0), weighted[position])
        return _ranks(best)


class LatestIndex:
    """The one index a process keeps, replaced when the entries it was built from change."""

    def __init__(self) -> None:
        self._key: IndexKey | None = None
        self._index: KeywordIndex | None = None

    def get(self, key: IndexKey) -> KeywordIndex | None:
        return self._index if key == self._key else None

    def keep(self, key: IndexKey, index: KeywordIndex) -> KeywordIndex:
        self._key, self._index = key, index
        return index


# Module level, as the tokenizer is cached: a process builds the index once and every search in
# it reuses the same one until ingest changes the entries.
LATEST = LatestIndex()


async def index_key(session: AsyncSession, tokenizer: SearchTokenizer) -> IndexKey:
    row = (await session.execute(select(func.count(), func.max(SearchEntry.id)))).one()
    return IndexKey(row[0], row[1], tokenizer.user_words_digest)


async def _entries(session: AsyncSession) -> list[IndexedEntry]:
    rows = await session.execute(
        select(
            SearchEntry.id,
            SearchEntry.section_id,
            SearchEntry.source,
            SearchEntry.content,
            Document.event_date,
        )
        .join(Section, Section.id == SearchEntry.section_id)
        .join(Document, Document.id == Section.document_id)
        .order_by(SearchEntry.id)
    )
    return [IndexedEntry(*row) for row in rows]


async def keyword_index(
    session: AsyncSession, tokenizer: SearchTokenizer
) -> KeywordIndex:
    """The process's index for the stored entries, built when they changed since the last one."""
    key = await index_key(session, tokenizer)
    return LATEST.get(key) or LATEST.keep(
        key, KeywordIndex(await _entries(session), tokenizer)
    )
