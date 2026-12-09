# Feature: The search finds every part of a question

## Why

The sample news files already carry labels written when each file was made: `exposure`, `targets`,
`tickers` and `significance`. The search does not use them. Ingest drops them, the question's split
does not say which labels each part is about, each part keeps a fixed 8 sections, and the keyword
side counts how often a word occurs in one section without knowing how rare the word is.

Measured on the 102 sample files, without a model:

- The six-part question in `tests/data/multi_part_question.json` has 38 file rows its parts are
  about (34 files). Today 17 to 19 of them reach the model when it is asked in Chinese, 23 to 24 in
  English. Taken by their labels, all 38 are candidates.
- "微軟發債" (Microsoft's bond) finds the 2026-12-01 Outlook outage first, a file with no bond in
  it; the bond file is third.
- The interest-rate part, asked in Chinese, cuts the question into 近期 / 利率政策 / 事件. No file has
  the word 利率政策. 事件 matches the 事件發生 heading of every file, so 104 sections tie and the
  first 16 rows the table happens to return are kept.

## What changes

1. **Keyword side (graph break ③).** The question is cut with jieba's search mode, so 利率政策 also
   yields 利率 and 政策. The keyword score is BM25, computed in Python over the knowledge base, so a
   rare word weighs more than a common one and repeats stop adding after a point. Hits with the
   same score are ordered by section and entry id, so the same data always gives the same list.
2. **Labels kept (break ①).** Ingest stores each file's `exposure`, `targets`, `tickers` and
   `significance` on its document.
3. **Labels asked for (break ②).** The question's split, the one model call it already makes, also
   returns for each part the labels it is about. The values are limited to the exposure
   vocabulary, the targets 1 to 5 and the tickers the knowledge base holds, and the program checks
   them.
4. **Whole pool per part (break ④).** Each part takes every file with its labels as candidates,
   ranks them by the same keyword and vector scores, and gives one section per file. The parts'
   pools are taken in turn until one character budget for the whole question is full. The files
   that do not fit are counted per part and the model is told how many there are. Each part's own
   hybrid search runs as today and its hits are kept, so a wrong label cannot lose what the search
   finds now.

The graph break where Chinese questions miss English files and the reverse (⑤) is not fixed on its
own: those files are in the label pools of the parts that ask about them.

## User stories

### US1: A keyword search ranks the file about every word first

A user, or the `search` command, asks "微軟發債".

1. The first hit is `2026-10-29-microsoft-25-billion-bond`.
2. The same question on the same data always returns the same list.
3. A question word that no file contains does not stop its parts (利率, 政策) from matching.

### US2: Each part of a question reaches the files it is about

A user asks the six-part question in Chinese or in English.

1. Every one of its 38 file rows reaches the model, for each recorded split.
2. Every section the question's own search finds today still reaches the model.
3. The model is told how many files of a part's labels did not fit.

### US3: Wrong or unknown labels are refused

1. A label outside the vocabulary, a target outside 1 to 5 or a ticker the knowledge base does not
   hold is refused for its own part only: that part takes no pool and is searched as today; the
   other parts go on. The answer's record names the part and the refused values.
2. A part with no labels is searched as today.

### US4: Documents without labels keep working

A user's own documents have no front matter. Their parts take no label pool and are searched by
keyword and vector as today, with the new keyword score.

## Requirements

- FR-001: The query is cut with `jieba.lcut_for_search`, without its one-character words;
  documents keep their current cut. A question the data does not cover still finds nothing.
- FR-002: The keyword score is BM25L from `bm25s`, built once per process from the knowledge base
  and rebuilt when ingest changes it. The date condition of today's search keeps applying.
- FR-003: Candidates with equal scores are ordered by section id, then entry id.
- FR-004: `tokenizer.query_clauses` is removed; nothing in the product keeps a copy of it.
- FR-005: Ingest stores `exposure`, `targets`, `tickers` and `significance`. A knowledge base built
  before this is cleaned and rebuilt by the program, as feature 021 does.
- FR-006: The split's reply schema lists the allowed values as enums; the program checks them again
  and refuses a part's labels as US3 says.
- FR-007: The label pool of a part is every file matching any of its labels, under today's date
  condition; one section per file, ranked by the hybrid score.
- FR-008: The pools are added to today's sections, taken in turn across the parts, up to one budget
  for the question fixed in T001; nothing today's search keeps is removed.
- FR-009: Each answer's record keeps, per part, its labels, any refused values, its pool size, how
  many files were kept and how many did not fit.

## Success criteria

- SC-001: On the 102 sample files, the 41 search questions of `tests/data/search_yield.yaml` are at
  least 55 / 0 / 25 / 26 / 2, with the answer table extended by its own rule (a file counts when its
  text names the name). On the 71 files committed today they are no lower than today.
- SC-002: "微軟發債" finds `2026-10-29-microsoft-25-billion-bond` first, asserted by name in
  `tests/search/test_yield.py` on the 102 files.
- SC-003: H001 to H020 in `tests/data/search_gold.json`: 63 of 63 gold files reach the model, from
  the splits recorded in T006, without a model.
- SC-004: The six-part question: 38 of 38 file rows reach the model for each split recorded in T006.
- SC-005: For each split of the six-part question recorded in T006, the labels the model gave are
  compared by the program with the labels in `tests/data/multi_part_question.json`; each part's
  expected label is among those given. The number of labels each part was given and its pool size
  are reported too.
- SC-006: For the six-part question and the holdings question, the characters and tokens sent to the
  model are reported next to today's.

T001 measures, without a model, the budget and the characters each question would send, against
today. These numbers go to the maintainer on their own before item 4's code is written. If the
questions would send more than today, he decides whether that is accepted.

A gold file or row that the measurement shows no label and no search reaches is named in
`research.md` with the reason before item 4's code is written, and taken to the maintainer.

## Not done

- A separate label for opinions; a change to the truth format or to the 102 files.
- Bigram cuts and English stemming.
- Labels for a user's own documents without front matter.
- Prices, answer length, the page.
