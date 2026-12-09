# Plan: The search finds every part of a question

The work follows `contract.json` in this folder: item 3 (the keyword side), item 4 (labels and
pools), item 5 (delivery). The reviewer opens one item at a time and runs its checks before the
next.

## Item 3: the keyword side (break ③)

- `chat_bridge/tokenizer.py`: `query_terms(tokenizer, question, expansions)` cuts with
  `lcut_for_search` and drops one-character words; `query_clauses` and its tests go.
- `chat_bridge/search/keyword_index.py` (new): builds the `bm25s` BM25L index from
  `search_entries` (the entry's words as ingest stores them), keyed by the entries' count, highest
  id and user words; scores a query, keeps the entries that hold a word and pass the date
  condition, and sorts them by score, section id, entry id.
- `chat_bridge/search/service.py`: the keyword half of the hybrid query is replaced by the
  index's candidates; the vector half and RRF stay. The snippet uses the query terms.
- `pyproject.toml`, `uv.lock`: `bm25s==0.3.17`.
- Tests: `tests/test_tokenizer.py`; `tests/search/test_keyword_index.py` (new, fast: ties, date
  mask, rebuild after a change); `tests/search/test_yield.py` unchanged and still at the baseline on
  71 files.
- `README.md` and `README_tzh.md`: the keyword search is BM25 (README.md:93-94). The line on
  re-running ingest after editing the synonyms stays true: the synonyms are jieba user words, so
  the document cut depends on them.

## Item 4: labels and pools (breaks ①, ②, ④)

- `chat_bridge/ingest/sections.py`, `ingest/models.py`, `ingest/service.py`: the four labels in the
  front matter model and on `documents`.
- `chat_bridge/chat/split.py`, `chat/split_prompt.md`: each part's `exposure`, `targets`, `tickers`;
  the enums built per question and passed as today's schema; values checked again, a refused value
  dropping only its part's labels.
- `chat_bridge/search/service.py`: `label_pool(labels)` returns each matching file's best section by
  the hybrid score, under today's date condition.
- `chat_bridge/chat/service.py`: `gather_sections` adds the pools to today's sections, in turn
  across the parts, up to the question's budget; the count of files that did not fit goes to the
  model; labels, refused values, pool sizes and counts go to the record.
- `README.md` and `README_tzh.md`: step 3 of how chat finds passages (README.md:96-99,
  README_tzh.md:76-78).
- `chat_bridge/chat/answer_prompt.md`: one sentence on the "more files" line.
- Test data: `tests/data/search_gold.json` (new: H001 to H020, gold files, recorded splits with
  labels); `tests/data/multi_part_question.json` (labels each part is about; recorded splits with
  labels).
- Tests: ingest, split and gather tests (fast); `tests/search/test_gold.py` (new, slow: SC-003);
  `tests/search/test_multi_part_question.py` (slow: SC-004 and SC-005).
- T006, before the item's checks: one real run, the count of calls asked first.

## Item 5: delivery

- The maintainer's stash `1205` back in the tree: 31 news files in `data/truth/` and
  `tests/data/number_conversions.md`.
- `tests/data/search_yield.yaml`: the answer table extended by its own rule, its "71 files" line
  updated, the baseline unchanged.
- `tests/search/test_yield.py`: one assertion that "微軟發債" finds
  `2026-10-29-microsoft-25-billion-bond` first.
- `tests/search/test_multi_part_question.py`: the latest event date of the sample files.
- The whole slow suite once in the container, with the maintainer's approval.

## Not touched

The vector side, prices, the page, the truth format.
