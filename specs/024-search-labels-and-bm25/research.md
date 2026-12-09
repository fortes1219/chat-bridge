# Research: The search finds every part of a question

## Packages

| Need | Package | Version | License | Size | Dependency declared in | Called in |
|---|---|---|---|---|---|---|
| Cut the question with jieba's search mode (decision 1) | jieba | 0.42.1 | MIT | none added: already a dependency | `chatchat-space/Langchain-Chatchat@49165d6af443:libs/chatchat-server/pyproject.toml:33` | `chatchat-space/Langchain-Chatchat@49165d6af443:libs/chatchat-server/chatchat/server/file_rag/retrievers/ensemble.py:37-40` |
| Score the keyword side with BM25 over the knowledge base (decision 2) | bm25s | 0.3.17 | MIT | wheel 76,467 bytes; requires numpy, already locked | `run-llama/llama_index@abf5e30743f8:llama-index-integrations/retrievers/llama-index-retrievers-bm25/pyproject.toml:36` | `run-llama/llama_index@abf5e30743f8:llama-index-integrations/retrievers/llama-index-retrievers-bm25/llama_index/retrievers/bm25/base.py:26`, `:111-112` |
| Keep each file's labels on its document (decision 4) | SQLAlchemy | 2.1.9 | MIT | none added: already a dependency | `Azure-Samples/rag-postgres-openai-python@ecaafc4:src/backend/pyproject.toml:13` | `Azure-Samples/rag-postgres-openai-python@ecaafc4:src/backend/fastapi_app/postgres_models.py:4`, `:54` |
| The labels in the split's reply, refused when not allowed (decision 5) | pydantic | 2.14.3 | MIT | none added: already a dependency | `fastapi/full-stack-fastapi-template@77e550a:backend/pyproject.toml:10` | `Azure-Samples/rag-postgres-openai-python@ecaafc4:src/backend/fastapi_app/rag_advanced.py:76-108` |
| Read a part's label pool with one query (decision 6) | SQLAlchemy | 2.1.9 | MIT | none added: already a dependency | `Azure-Samples/rag-postgres-openai-python@ecaafc4:src/backend/pyproject.toml:13` | `Azure-Samples/rag-postgres-openai-python@ecaafc4:src/backend/fastapi_app/postgres_searcher.py:35-50` |

## Advisories

OSV for bm25s 0.3.17: none (2026-12-04). The other packages are already locked and were checked
with the lock file in feature 021. Checked again with `uv.lock` before delivery.

## Decisions

### 1. The question is cut with jieba's search mode

The question is cut with `jieba.lcut_for_search`, which returns the word and its shorter words
(利率政策 also yields 利率 and 政策). Documents keep their full cut, which already holds the short
words. Langchain-Chatchat, the closest project (Chinese, jieba, BM25 and vectors), cuts with the
same call (`ensemble.py:37-40`), there for both documents and questions; here only the question
changes. jieba's own docstring: "Finer segmentation for search engines".

Words of one character are dropped from the question, as jieba drops them when it picks a text's
keywords (jieba 0.42.1 as installed, `jieba/analyse/tfidf.py:101`: `if len(wc.strip()) < 2 or
wc.lower() in self.stop_words`). Without that, a question the data does not cover finds files
through one common character: counted over the 71 sample files, front matter and tables
included, 是 of 世界盃冠軍是誰 is in all 71, and 起 or 做 of 起司蛋糕怎麼做 in 4, while none of
their longer words is in any; such a question would then reach the model with unrelated sources
instead of the fixed "not in the data" answer. The cost: a name the dictionary cuts into single
characters, and that no keyword group or synonym holds as a word, is found by the vector side
only. The old query matched such runs as a phrase.

Rejected: keeping `query_clauses`. It is a rewrite of MaxKB's `to_query`, which is GPL; it is
removed (FR-004).

### 2. BM25L in Python, one index per process

PostgreSQL's `ts_rank_cd` counts matches in one section and uses no statistics of the whole
knowledge base (PostgreSQL 16 manual 12.3.3: "the ranking functions do not use any global
information"). The BM25 extensions cannot be loaded into the embedded server (it builds only
PostgreSQL and pgvector: `pixeltable/pixeltable-pgserver@36dc59dcbbc3:pgbuild/Makefile:39`, `:54`,
`:61`, `:74-78`), and two of them are AGPL.

So the score is computed in Python with `bm25s`, as LlamaIndex does. The variant is BM25L, the
default of Haystack's in-memory store
(`deepset-ai/haystack@9ed16e372d84:haystack/document_stores/in_memory/document_store.py:137`); it
lowers the penalty on long sections. Its parameters are the package defaults. Measured on the
recorded splits: with the package's default (`lucene`), the two English splits of the six-part
question lose the 2026-06-17 FOMC decision; with BM25L they keep it.

The synonym expansions are query words like the question's own, with the same weight. RAGFlow
gives them a quarter (`infiniflow/ragflow@6ca1aef52e86:rag/nlp/query.py:97`). Measured in the
first run (today's cut, the default variant, per entry), a quarter gave 55 / 0 / 25 / 26 / 2 against
56 / 0 / 24 / 26 / 2 at full weight: one target slot fewer, one first hit more. Not better, so the
expansions keep full weight.

The index is built from `search_entries` the first time a process searches, and built again when
the entries change. The question's words become token ids and scores with the package's
`get_tokens_ids` and `get_scores_from_ids`; for BM25L the package adds, to every entry, the score
of each query word it lacks (`xhluca/bm25s@bfcd98e1fe17:bm25s/__init__.py:572`, `:581`,
`:612-614`), which is taken off so that only entries holding a word are candidates. The date
condition is applied to those candidates before the best are kept, as today's query applies it
before its LIMIT. Rebuilding after a change is what an IDF index needs; open-webui's build per
question costs the whole knowledge base each time and is not used.

The index is kept while the count of entries, the highest entry id and the tokenizer's user words
stay the same. Ingest deletes and inserts entries, so every write changes the count or the
highest id. Only a knowledge base dropped and rebuilt to exactly the same count and highest id,
with other text, would leave an open process on the old index; the program rebuilds the
knowledge base only when it starts or in a separate `ingest` run.

Cost: it grows with the knowledge base, once per process. On the 102 files (465 entries, 34,812
words) a build took 0.58 to 0.64 seconds with a traced peak of about 4 MB. The `search` command
builds it on every run. The package can save and load an index; it is not used, because a saved
index would need its own check that it still matches the knowledge base, and a build is under a
second at this size.

### 3. Equal scores have one order

PostgreSQL 16 manual 7.6: "When using LIMIT, it is important to use an ORDER BY clause that
constrains the result rows into a unique order." Candidates are sorted by score, then section id,
then entry id. Today the order of tied rows depends on where they sit in the table.

### 4. Ingest keeps the labels

`exposure`, `targets`, `tickers` and `significance` become columns of `documents`. A knowledge base
built before is found by the existing schema check and cleaned and rebuilt by the program (feature
021, decision 5); no extra table and no back-fill.

### 5. The split returns labels per part, from fixed lists

The split already returns parts, the strategy flag and the price lookups. Each part gains
`exposure`, `targets` and `tickers`. The reply schema lists the allowed values as enums: the
exposure vocabulary in `docs/exposure_vocabulary.md`, targets 1 to 5, and the tickers the knowledge
base holds, read when the question arrives. The program checks the values again.

Precedent: the Azure sample lets the model fill typed filter arguments and checks them against
allowed fields and operators before they become a WHERE clause (`rag_advanced.py:76-108`,
`postgres_searcher.py:35-50`).

A refused value affects only its own part: that part takes no pool and is searched as today, the
others go on, and the record names the part and the values. This is the shape of the fix that keeps
the answer when the strategy proposal is not in shape: the bad piece is refused, the rest is kept.
The page is not changed: a refused part is searched exactly as today, so the answer loses nothing
against today.

The schema passes from `split.py` to the program's `reply_in_shape` unchanged
(`chat/programs.py:123-127`), so the enums need no change in the program modules.

### 6. A part's pool is every file with its labels

The pool of a part is every document matching any of its labels, under today's date condition. The
split gives no period for the question, so none is used. The pool is ranked by the same hybrid
score, and each file gives its best section:
Elasticsearch's field collapsing keeps "only the top sorted document per collapse key"
(`elastic/elasticsearch@9297d0b8b4c6:docs/reference/search/search-your-data/collapse-search-results.asciidoc:4-6`).

### 7. Fill to a budget, then say how many did not fit

The kept sections are added round by round across the parts, then cut at a character budget, as
LightRAG takes its lists in turn and truncates by tokens
(`HKUDS/LightRAG@47038cf:lightrag/operate.py:6698-6749`, `:6893-6923`). The files that do not fit are
counted per part and the count is given to the model. There is one budget for the whole question.

The budget is not the smallest value that just keeps SC-003 and SC-004: that would be tuned to the
answers of these 21 questions. T001 gives a curve: for several budgets, the gold files and rows reached and the characters
sent, on 102 and on 71 files. The chosen value leaves room above the curve's knee, with the reason
written here. The reviewer's 7 held-out questions are split in T006 and their lists go to the
reviewer to check; the budget is not set from them.

### 8. The pools are added to today's sections

Today's sections (the question's own search and each part's) stay; the pools are added and
duplicates removed, as LangChain's MultiQueryRetriever takes the unique union of its lists
(`langchain-ai/langchain@30c4e38:libs/langchain/langchain_classic/retrievers/multi_query.py:180-183`).
A wrong label can only add sections.

## Measurements so far (no model, 2026-12-04)

On the 102 sample files, from the recorded splits, keyword side only:

| Keyword side | 41 questions | "微軟發債" first | Gold lost | Six-part rows lost |
|---|---|---|---|---|
| Today | 57 / 0 / 24 / 26 / 2 | no | - | - |
| Search-mode cut and BM25L, per entry | 56 / 0 / 25 / 26 / 2 | yes | 0 | 8 |

Of the 8 rows lost, 6 were kept today only by the order of tied rows; 2 are the 2026-07-16 TSMC
results asked in English. Label pools (read from the front matter): the interest-rate part 27
files and 9 of 9 rows; AI spending 48 files, 10 of 10; TSMC 25 files, 3 of 3; US indices 33 files,
8 of 8; bullish institutions 26 files, 5 of 5; warnings 21 files, 3 of 3.

## Runs

- T001 (no model, one container run, after item 3 and before item 4's code, when the maintainer
  says the machine is free): the budget curve, SC-001 to SC-004 on 102 and 71 files, and
  the characters the six-part and holdings questions would send, against today. The parts' labels
  in T001 are set by the writer from what each part asks (not given by a model), so T001 shows what
  can be reached; SC-003 and SC-004 are judged on the splits recorded in T006.
- T006 (real model, the maintainer's approval first, with the count of calls): splits with labels
  recorded for H001 to H020, the six-part question and the reviewer's 7 held-out questions (their
  wording as recorded in an earlier run, not read from the held-out file); for each,
  the labels given, any refused, and the pool sizes; the characters and tokens of the six-part and
  holdings questions answered.
