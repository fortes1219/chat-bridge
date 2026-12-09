# Research: Collect makes truth files as the 71 were made

## Packages

| Need | Package | Version | License | Size | Dependency declared in | Called in |
|---|---|---|---|---|---|---|
| Have the person's own Claude Code list the events and their source pages on the channels | Claude Code CLI (installed and logged in by the person) | the person's | proprietary, the person's own install | none added | `hoangsonww/AI-News-Briefing@be45130:briefing.sh:169` (the script starts the CLI it finds) | `hoangsonww/AI-News-Briefing@be45130:briefing.sh:169` (`"$binary" -p …`) |
| Have the person's own Codex do it, with live web search and nothing else | Codex CLI (`@openai/codex`, installed by the person) | 0.166.0 or later | Apache-2.0 | none added | `oEdyb/cron-agents@b006570:config.example.yaml:62-89` | `oEdyb/cron-agents@b006570:config.example.yaml:65`, `:68`, `:79`, `:82`, `:86` |
| Have Claude Code, with no tool, write an event as a record and judge each item, in a JSON schema the program reads | Claude Code CLI | the person's | proprietary, the person's own install | none added | `HKUDS/Vibe-Trading@2134f40:agent/src/providers/claude_cli.py:55-61` (`--restricted`, `--strict-mcp-config`, `--tools ""`, `--no-session-persistence`) | `HKUDS/Vibe-Trading@2134f40:agent/src/providers/claude_cli.py:280-290` (`-p`, `--json-schema`), `:345-346` (no `structured_output` raises) |
| Have Codex, in a read-only sandbox, answer in a JSON schema that a step with write access then reads | Codex CLI | 0.166.0 or later | Apache-2.0 | none added | `openai/codex@af71942:.github/workflows/issue-deduplicator.yml:61-66` (`sandbox: read-only`) | `openai/codex@af71942:.github/workflows/issue-deduplicator.yml:84-98` (`output-schema`), `:371-379` (the writing step parses it) |
| Read each source page's main text, title, site and date | trafilatura | 2.4.0 | Apache-2.0 | none added: feature 013 | `langroid/langroid@fc879d6:pyproject.toml:67` | `langroid/langroid@fc879d6:langroid/parsing/url_loader.py:317` |
| Read an RSS or Atom feed's items | feedparser | 6.0.14 | BSD-2-Clause | none added: feature 013 | `lemon24/reader@144f6ec:pyproject.toml:38` | `lemon24/reader@144f6ec:src/reader/_parser/feedparser.py:63` |
| Check a record's shape and refuse a passage that is not in the text it cites | pydantic | 2.14.3 | MIT | none added: already a dependency | `567-labs/instructor@0acb3a1:pyproject.toml:15` | `567-labs/instructor@0acb3a1:examples/validators/citations.py:9-15`, `:18` (an `AfterValidator` that raises when the citation is not in the text) |
| Read the targets, sections, keys and exposure words from the two docs | markdown-it-py | 4.3.0 | MIT | none added: already a dependency | `jupytext/jupytext@6dd0522:pyproject.toml:36` | `jupytext/jupytext@6dd0522:src/jupytext/myst.py:350`, `:384` |
| Write the front matter in the sample files' layout | ruamel.yaml | 0.19.1 | MIT | none added: feature 013 | `conda/conda@bdbad68:pyproject.toml:45` | `conda/conda@bdbad68:conda/common/serialize/yaml.py:55`, `:60` |
| Read the daily closes for the market section (feature 013's code) | yfinance | 1.8.0 | Apache-2.0 | none added: already a dependency | `TauricResearch/TradingAgents@9fa1196fffbc:pyproject.toml:30` | `TauricResearch/TradingAgents@9fa1196fffbc:tradingagents/dataflows/vendors/yahoo/market.py:6`, `:34` |
| Read a Taiwan day Yahoo lacks from FinMind (feature 013's code) | requests | 2.34.2 | Apache-2.0 | none added: already locked through yfinance | `FinMind/FinMind@d89a84a:pyproject.toml:30` | `FinMind/FinMind@d89a84a:FinMind/utility/request.py:31` |

## Advisories

No package is added. Queried on 2026-11-26 at `https://api.osv.dev/v1/query`: pydantic 2.14.3 and
pydantic-core 2.50.4, none (the same query for pydantic 1.10.0 returns GHSA-mr82-8j83-vxmv, so an
empty answer is a real answer). trafilatura, feedparser, ruamel.yaml, markdown-it-py, yfinance,
requests and their dependencies were queried for feature 013 the same day: none.

## What this changes in features 013 and 015

- Feature 013's collected pages are gone: no file in `local_data/collected/`, no front matter of
  its own, no feed item written from its summary. Its decisions A (no model writes what is
  collected), E (where collected pages go) and F (`event_date` is the page's date) are replaced by
  the decisions below. Its market moves of news files are kept and used for each new file.
- Feature 015's ingest after collecting is gone (its decision 6), and the agent no longer returns
  pages but events with their pages (its decision 1). Its channel list, the agent's start, and the
  check that a page is on its channel's site are kept.
- The command's default folder is `data/truth`.

## Decisions

### 1. Three known pieces put together, not one project's way

- **Decision**: The agent reads and answers in a JSON schema; the program holds the sources, checks
  the record and writes the file.
- **Rationale**: Each piece has a precedent; no project read does the whole. A read-only agent run
  with an output schema, parsed by a later step that has write access: Codex's own issue
  deduplicator (`issue-deduplicator.yml:61-66`, `:84-98`, `:371-379`). A logged-in Claude Code with
  no tool and `--json-schema`, an answer without the structured output raising: Vibe-Trading
  (`claude_cli.py:55-61`, `:280-290`, `:345-346`). A fixed vocabulary as a strict schema's enum,
  checked again by the program, which raises on a value outside it: Codex's issue labeler
  (`.github/scripts/issue_labeler.py:94-105`, `:133-138`). Sources held by the program and cited by
  number, a number past the list removed: STORM (`stanford-oval/storm@fb951af:knowledge_storm/storm_wiki/modules/storm_dataclass.py:271-278`).
- **The other way, not followed**: news projects built on an agent CLI often let the agent write the
  files ("Use the `Write` tool to save the file", `hoangsonww/AI-News-Briefing@be45130:prompt.md:141`;
  the agent saves the report and runs the validator, `draco-agent/tech-news-digest@c3aeafb:references/digest-prompt.md:139-144`). Here the agent reads other people's pages, which can carry instructions, so it gets no tool that writes; what it answers is checked before the program writes anything.

### 2. A passage must be in its page, exactly, white space aside

- **Decision**: Each item carries the passage of its source it rests on. The program looks for the
  passage in the same page text the agent was given, with runs of white space made one space on
  both sides, and refuses the record when it is not there. The passage is not written into the
  file; it is only for the checks.
- **Rationale**: instructor's exact-citation example keeps a fact only when its quote is found in
  the text (`docs/examples/exact_citations.md:37-50`, `:97-100`), and its validator example raises
  (`examples/validators/citations.py:9-15`); spacy-llm finds spans with `str.find`
  (`explosion/spacy-llm@c62a961:spacy_llm/tasks/util/parsing.py:15-45`).
- **Alternatives considered**: Fuzzy matching. instructor's library check allows a few character
  errors (`docs/concepts/citation.md:182`), and langextract accepts fuzzy and partial matches by
  default (`google/langextract@b349919:langextract/resolver.py:184-186`); a partial match of a long
  Chinese passage was reported to cover two characters (langextract issue 289, reported by a
  lookup, not reopened). A passage that is not in the page is what the check is for, so it is not
  loosened.

### 3. A second reader, because a found passage does not make a true item

- **Decision**: After the program's checks, another run of the agent, with no tool and without the
  writing run, gets each item and note with its passage, and answers for each, with a reason,
  whether it says only what the passage says.
- **Rationale**: instructor's own documentation says its citation check "Only validates quotes, not
  the accuracy of extracted facts themselves" (`docs/concepts/citation.md:183`). The shape of the
  check is Ragas' faithfulness metric: a model judges "a series of statements based on a given
  context" and returns a verdict and a reason for each
  (`explodinggradients/ragas@8c63f10:src/ragas/metrics/_faithfulness.py:59-61`, `:73-74`; Apache-2.0).
- **Said plainly**: no news collector read checks its items with a second model run; the
  digest validator read checks form only ("No network or semantic fact checking",
  `draco-agent/tech-news-digest@c3aeafb:scripts/validate-digest.py:4-5`). The second reader is the
  same person's program in a new run, so it is a separate reading, not a different model.

### 4. One more ask with the reasons, then a refusal

- **Decision**: A record that fails a program check or the second reader goes back to the writing
  run once, with the reasons; the new record is checked from the start; a second failure refuses
  the event.
- **Rationale**: instructor gives the validation error back to the model and asks again
  (`instructor/v2/core/retry.py:361-368`), once by default (`max_retries` 1 after the first try,
  `:172`, `:418`), and raises after the last (`:389-397`).

### 5. What bears on the collection targets

- **Decision**: The search is told the targets and the events the folder already has; a record must
  name at least one target from the list; pages given as addresses that bear on none are named and
  not written.
- **Rationale**: A relevance gate is a model's yes or no on the text (LangChain's chain filter,
  `langchain-ai/langchain@30c4e38:libs/langchain/langchain_classic/retrievers/document_compressors/chain_filter_prompt.py:1`, `chain_filter.py:68-79`); here the answer is the list of targets, so a story on none of them cannot become a record.

### 6. Numbers are converted as the 71 were, and checked three ways

- **Decision**: The agent converts the numbers of section 3 of the format and lists each conversion.
  The program refuses a title or item that still has 萬, 億, 兆 or 碼 right after a digit or one of
  〇零一二兩三四五六七八九十百千半, and a conversion whose original is not in its page or whose result
  is not in the file; the second reader sees each item with its passage. Each conversion is added to
  `tests/data/number_conversions.md`.
- **Rationale**: This is how the 71 files were made (format section 3: the conversions are recorded
  in that file). Names and set phrases (兆豐金, 萬一) have no numeral before the character, so they
  pass.
- **Where the record goes**: `tests/data/number_conversions.md` is the record of the sample's
  conversions, so rows are added only when the files go to `data/truth`; with `--into` another
  folder, each conversion is shown in the terminal and nothing in the repository changes, so the
  smallest real run (into a copy) leaves the working tree as it was. A row already in the record is
  not added again. No program reads the record; it is the format's account of the conversions.
- **What the program cannot catch**: a quantity with no numeral before the character, such as
  數萬, 幾億 or 上兆, passes the program's rule; it is left to the agent's instructions and the
  second reader, who sees the passage (an inference from the rule, not measured).
- **Alternatives considered**: Converting in code from the number as written, the practice an AWS
  post on extraction describes ("We ask for the number exactly as written and do unit conversion in
  code", reported by a lookup). It needs a table of Chinese numerals, units and phrases (成, 碼,
  民國年), which this project does not have.

### 7. The rules come from the two docs; the schema is built from them

- **Decision**: The targets (the numbered list after 「採集目標」), the sections (section 二's
  headings, 「（可省）」 marking the optional one), the front matter keys (section 一's table) and
  the exposure words are read with markdown-it-py; the markets come from `data/market_series.json`.
  They become the enums of the record's schema, and the two docs are given to the agent as its
  rules with one file of the folder as an example. A doc that yields none of them, or a key the
  program does not write, stops the command.
- **Rationale**: A format spec read from a file into the prompt is how Fabric keeps its patterns
  (`danielmiessler/Fabric@d3ee2c3:internal/plugins/db/fsdb/patterns.go:147-150`); langextract asks
  for "a high-quality example to guide the model" (`README.md:69`). Enums checked again in code
  follow Codex's labeler (decision 1). The keys are the program's because `ingest` and the market
  section read them.

### 8. Each item in its source's language

- **Decision**: An item citing a source whose `lang` starts with `zh` must have a Han character; an
  item citing a source in another language must have none.
- **Rationale**: Format section 4 ("每一條用它來源的語言寫"). It is a check the program can make, so
  it is not left to the model (the project's rule: what code can decide is not given to a model).

### 9. Source fields

- **Decision**: `url` is the page the command opened; `published` is the date trafilatura reads from
  the page, `unknown` when there is none; `accessed` is the day the page was read (decision 26);
  `format` is `html`;
  `publisher` and `lang` come from the record. Sources are numbered `s1`, `s2`, … in the order the
  event's pages were given, keeping only those an item cites.
- **Rationale**: Format section 1's `sources` row: 「查不到發表日寫 unknown，不用讀取日頂替」.

### 10. Nothing half made goes into the folder

- **Decision**: The daily closes are read once, for the span of the events' dates (feature 013's
  21 days on each side), before any record is written. Each file is made in a temporary folder,
  feature 013's market section is added to it, and only then is it moved into the folder; its
  conversions are added after.
- **Rationale**: The market section is part of every truth file; a file without it, or a file
  written before its checks, would be a file the 71 are not like. When the closes cannot be read,
  the command stops before spending the agent's runs.
- **A run stopped part way** (Ctrl+C): a file is written beside its name with a `.part` suffix and
  renamed onto the name (`os.replace`), and the part is removed when the write is stopped, so no
  half file is left. A file already in the folder holds its event (decision 11), so the next run
  does not write it again, and its conversions are not added twice. A test stops a run in its
  second event and runs it again. Left open: a run stopped after a file is renamed into the folder
  and before its conversions are added leaves that file's rows out of the record, and the next run
  does not add them, as it does not write the file again.

### 11. An event the folder has is not written again

- **Decision**: The files of the folder dated on or after the start date (by their file names) are
  read; their titles and dates are given to the search, and an event whose source pages are all
  cited by one of them is not written.
- **Rationale**: The start date is the folder's latest event date, and a run picks up where the
  folder ends (feature 015 decision 5), so the events of that day may be in it already. Only those
  files are read, so the cost grows with the run, not with the folder.
- **The same event under other pages**: an event can come back with pages the folder's file does
  not cite, from addresses above all, where the search is not told what the folder has. So the
  writing run, from the channels and from addresses alike, is given the folder's files of the
  event's date (name and title) and answers `same_as`: one of those names, or null; a name means
  the event is not written. The model is given the existing items and returns which ones the new
  one duplicates, as Codex's issue deduplicator does
  (`openai/codex@af71942:.github/workflows/issue-deduplicator.yml:68-98`); `same_as` is a nullable
  enum of those names, written as Codex's issue labeler writes its product
  (`.github/scripts/issue_labeler.py:95-98`). Only the files of that date are read.

### 12. No ingest

- **Decision**: `collect` ends with the ingest command when it wrote a file, and does not ingest.
- **Rationale**: The person ingests with their own command after collecting, as the 71 files were
  ingested.

### 13. A page read at another address after a redirect

- **Decision**: When a page redirects to another site, that site's robots.txt is read and followed
  too; from the channels, the address a page is read at must still be on its channel's site, and
  a page that moved off it is named and not used.
- **Rationale**: The channel list holds only sites whose robots file and terms allow automated
  reading (format section 5); a redirect could lead elsewhere after the check on the address the
  agent gave, and the file's `url` is the address the page was read at.

### 14. The source mark after an item

- **Decision**: An item ending with 。, 」 or ） has its `[sN]` right after it; any other item has
  one space before it.
- **Rationale**: The 71 files do so without exception: 166 items with no space, all ending with
  。; 344 with one space, ending with `.` or `…`. A test writes all 510 lines back as they are.

## Decisions after the first full run

Both lookups were made again from the start (2026-11-26); every line below was opened at the commit
given. These replace decision 3 (the second reader), and the parts of decisions 10 and 11 that
assumed one run searched, read and wrote with the events kept in memory.

### 15. Collecting and making truth files are two steps, with stored material between

- **Decision**: `collect` finds the events and reads their pages, and stores each event in
  `local_data/collected/`; `truth` reads only stored events and makes the files. `truth` reads no
  web page; the daily closes for the market section are the one request it makes.
- **Rationale**: Pipelines that fetch and then hand material to a model keep the two as separate
  stages with files between them:
  - karpathy/hn-time-capsule@ca02ebb: stages run "individually or all at once" (`README.md:33`):
    `fetch`, `prompt`, `analyze`, `parse`, `render` (`:46-50`), one folder per article holding
    `article.txt`, `prompt.md`, `response.md` (`:59-71`); `analyze` reads the stored prompt only
    (`pipeline.py:607-617`). It has no license file: its shape is cited, no code is taken.
  - grbtm/news-briefing-generator@e487450 (MIT): `fetch_content`, then `summarize_articles` with
    `depends_on: [fetch_content]` (`configs/workflow_configs.yaml:28-39`); the summaries are made
    from the stored `feed["scraped_text"]` (`src/news_briefing_generator/tasks/article_summarization.py:155`).
- **What it fixes**: the first version read an event's pages, asked the model, then read the next
  event's pages; the events found were kept in memory, so a stopped run searched again.

### 16. One model run per event, from its stored pages

- **Decision**: `truth` runs the model once per event with that event's stored pages; the agent is
  not given the whole store at once.
- **Rationale**: For many short documents the map shape is the one documented as effective: "Note
  that map-reduce is especially effective when understanding of a sub-document does not rely on
  preceding context. For example, when summarizing a corpus of many, shorter documents."
  (langchain-ai/langchain@9971fd8 `docs/docs/tutorials/summarization.ipynb:125-131`).
  hn-time-capsule makes one request per article (`pipeline.py:625-634`); news-briefing-generator
  one per article (`article_summarization.py:152-157`); "Each article is summarised individually,
  in a separate call, from the scraped text only." (picnet.com.au/blog/building-a-daily-ai-digest-of-global-health-news).
  Claude Code's own example of headless work over many files is one run per file, "Try it on three
  files first" (code.claude.com/docs best-practices.md:554-562).
- **Against one call for all**: the projects that give everything in one call pick headlines or
  write one summary, not one record per item; and a single pass was seen to drop items: "the LLM
  becomes lost towards the end and consistently excludes the last two stories"
  (blog.gdeltproject.org, Claude 2 on a whole broadcast transcript); "They dump all their fetched
  items into a prompt that says "summarize these." … and buries what matters." (dev.to/alanwest).
  No project was found that gives an agent a folder of stored articles and gets many structured
  files back in one run.

### 17. What was collected is removed once its event is done

- **Decision**: Once an event is a file, or the folder already has it, its folder in
  `local_data/collected/` is removed, and the collected folder too when it is left empty. An event
  that fails twice stays stored and is tried again by the next `truth`. Only a folder directly
  under the collected folder, named as `store.py` names event folders and holding an `event.json`,
  is ever removed. With `--into` another folder the events are removed the same way.
- **Rationale**: The maintainer asked for it: what was collected is cleared once the truth files
  are made, so nothing is left in the project. With nothing kept for done events, the store itself
  says what is left to do, as hn-time-capsule's stages skip an article whose output exists
  (`pipeline.py:610`) and write no output for a failed one, so it is tried again (`:639-640`).

### 18. At most five model runs at once, `--workers` to change it

- **Decision**: `truth` keeps at most `--workers` model runs under way at once, 5 by default.
- **Rationale**: 5 is the default of news-briefing-generator (`DEFAULT_MAX_CONCURRENT: int = 5`,
  `article_summarization.py:57`, with `asyncio.Semaphore(max_concurrent)` at `:135`), of NeMo
  Curator's LLM client (`max_concurrent_requests: int = 5`,
  NVIDIA-NeMo/Curator@5a78138 `nemo_curator/models/client/llm_client.py:85`, its semaphore at
  `:152-155`) and of hn-time-capsule's analyze stage (`max_workers: int = 5`, `pipeline.py:591`),
  whose command line names the option `--workers` (`:1453`). Each run uses the person's own
  subscription, so the README says how many run at once.
- **Events of one date**: they are made one after another (one lock per date), because an event
  is shown the folder's files of its date to say whether it is one of them (decision 11), and two
  events of one date made at once could not see each other's file. Events of different dates
  never share those files, so they run at once.
- **Events that end together**: naming the file, writing it, adding it to the list of the folder's
  events, adding its conversions and removing what was collected happen with no wait between them,
  so in the one event loop no other event runs in the middle. A stop cancels every run, and each
  run ends its process tree in its `finally` (`chat_bridge/chat/claude_code.py` `_reply_in_shape`).

### 19. `--limit N`

- **Decision**: `truth --limit N` makes only the first N stored events.
- **Rationale**: hn-time-capsule's `--limit` "Limit number of articles (for testing)"
  (`pipeline.py:1451`; it applies it when fetching, `:502-503`); Claude Code's "Try it on three
  files first" (best-practices.md:562).

### 20. The second model run is removed

- **Decision**: No second model run checks the items; the program's checks and the one more ask
  with the reasons stay.
- **Rationale**: Neither lookup found a news collector that checks its items with a second model
  run; the validator read checks form only ("No network or semantic fact checking",
  draco-agent/tech-news-digest@c3aeafb `scripts/validate-digest.py:4-5`). It made every event two
  model runs, four when sent back. In the one real run, the item it sent back held a fact the page
  had, outside the passage cited. For the 71 files the items were checked against their sources by
  another person after they were written; the reviewer does that before a commit.

### 21. What is stored for an event

- **Decision**: `event.json` holds the event's date and line, the dates it was asked for, when it
  was collected, and for each page its id, the address asked, the address read, title, site and
  date; `s1.txt`, `s2.txt`, … hold each page's text as it is given to the model, the same text the
  passages are looked for in. An event folder is written beside its name and renamed onto it.
- **Rationale**: hn-time-capsule keeps `meta.json` and `article.txt` per article (`README.md:64-66`).
  The input to one run stays far below Claude Code's 10 MB cap on standard input ("Piped stdin is
  capped at 10MB", headless.md:140).

### 22. The search is told what is stored too

- **Decision**: `collect` from the channels tells the agent the events of `data/truth` and the
  events stored in `local_data/collected/` from the start date; an event with the same pages is
  not stored again.
- **Rationale**: Without it a second `collect` before `truth` finds and reads the same events again;
  the folder of an event is named from its pages, so the same pages give the same folder.

## Decisions after the smallest real run of the second version

The reviewer compared the two files of that run (below) with the 71 and found three differences.

### 23. The full stop goes outside the quotation marks, checked

- **Decision**: An item that ends with a full stop inside a closing quotation mark (`."`, `。」`) is
  refused with that reason and asked once more, as with the other checks. The prompt does not
  restate the rule; the format it is given says it (section 4 b). Since decision 27 the program
  first moves that full stop outside, and the check refuses only what the move leaves.
- **Rationale**: In the run 15 of the 20 English quotations ended `."`. None of the 71 sample files
  ends an item so, and 280 items end with the stop outside (223 `".`, 57 `」。`). A program tells
  this without a model run.

### 24. `event_time` as the format says, with the markets' closes given

- **Decision**: The prompt says what the format's table of keys says: the time a source writes, or,
  in a file about a market's trading day, that market's close. The closes are given between
  `<markets>` tags from `data/market_series.json` (US 16:00 America/New_York, TW 13:30
  Asia/Taipei), so the agent does not write a close from what it knows.
- **Rationale**: The prompt said "only when a source writes the time", the opposite of the format
  for a market's day, and the run's file of the TAIEX's day had no `event_time`. Its market section
  came out the same, aligned by date (format section 7).

### 25. A keyword group that holds two things is not checked by the program

- **Decision**: No program check. The reviewer reads the keyword groups of each file before the
  maintainer commits it.
- **Rationale**: The format says each group is one thing's names. In the run 1 group of 18 held a
  company and its analyst (`[兆豐國際投顧, Mega International Investment Service, 黃國偉, Alex Huang]`).
  Telling a person's name from a company's needs a model run or a list of names, and the project
  has no such list.

## Decisions after the reviewer's check of a run on 2026-12-02

The two events stored on 2026-11-27 were made into files again on 2026-12-02, with the prompt,
format text and example of spec 021's T012.

### 26. `accessed` is the day `collect` read the page

- **Decision**: A source's `accessed` is the day its page was read: the moment `collect` stored
  the event (`collected` in `event.json`), as a date in the computer's time zone. It is no longer
  the day `truth` runs.
- **Rationale**: Decision 9 was made when one command read the pages and wrote the file on the
  same day. Since decision 15 `truth` can run days later: the run's two files said
  `accessed: 2026-12-02` for pages read on 2026-11-27 (`collected: 2026-11-27T04:01:53+00:00`).
  The date was also taken in UTC, so a run in Taipei before 08:00 wrote the day before. The 71
  files' sources were read on 2026-11-18 and say so.

### 27. The program moves the full stop out of the quotation mark, then checks

- **Decision**: Before the checks, the program moves the full stop (`.` or `。`) that ends an item
  inside its closing quotation mark (`"`, `”`, `」`, `』`) to after the mark: `."` becomes `".`,
  `。」` becomes `」。`. Only that one moves. A quotation in the middle of the item stays as
  written, and so does the last dot of `..."`, which the check of decision 23 still refuses. The
  other checks read the moved text. The prompt, the format text and the example are not changed,
  so the agent is given the same input as before.
- **Rationale**: In the run of 2026-12-02 both events were refused once and written when asked
  again, four runs for two events. The 2026-11-18 event was refused for this alone (three
  items); the 2026-11-25 event for this (nine items) and for one item not in its source's language.
  With the move the run would have been three runs. The quotation keeps its words. On the two files of the 2026-11-27 run,
  written before the check, the move changes 15 items, leaves none to be refused, and each of
  their 26 quoted spans is still in its stored page. guardrails names this order: `FIX_REASK`,
  "apply a static fix, check if the fixed value passed validation, if not then reask the LLM"
  (`guardrails-ai/guardrails@06d0ff2c5f9b:guardrails/types/on_fail.py:18-19`, `:30`;
  `guardrails/validator_service/validator_service_base.py:85-95`; Apache-2.0). The move is a
  pydantic field validator, which runs after the field's own validation and returns the value
  the model keeps (pydantic 2.14.3, installed `functional_validators.py:414`, the default mode
  `'after'`; `:45`, an after validator that returns a changed value).
- **Alternatives considered**: Asking the agent again, as decision 23 did: the cost above.
  Saying it in the prompt: the format the agent is given already says it, and the agent wrote 15
  of 20 English quotations with the stop inside. A changed prompt would also need a real run to
  show that it helps.
- **No precedent found for this move**: In CSL, the locale option `punctuation-in-quote` makes
  its processors place a comma or period inside or outside a closing quotation mark by program
  (CSL 1.0.2 specification, Locale Options; read in
  `Juris-M/citeproc-js@56e7ef310154748368665cc8a2be124e3c141832:src/queue.js:295`, used at
  `:1254-1259`). Its move out of the mark leaves `.`, `!` and `?` inside (`:718-722`), as they may
  belong to the quotation. Here the quotation keeps its words and is still in its source; only
  its last full stop is written after the mark, as format section 4 b and the 71 files' 280
  quoted items have it. A quotation that ends with an abbreviation (`U.S."`) would lose the
  abbreviation's dot inside the mark (`U.S".`). None of the 71 files or the two runs has one.

## Decisions after the reviewer's check of 2026-12-03

`collect --until 2026-12-01` stored 33 events (one search run, 756 seconds), and `truth --limit 3`
made the three of 11-18 in three runs (445 seconds). Every item rested on its page, but the files
were not written as the 71 were:

| | The 71 files | The three of 2026-12-03 |
|---|---|---|
| Items per file | median 6, 9 in 10 at 11 or fewer, at most 19 | 45, 47, 15 |
| Items' characters per file | median 629, 9 in 10 at 1,199 or fewer, at most 1,948 | 9,648, 8,536, 3,144 |
| Characters of an item from an English source | median 115, 9 in 10 at 190 or fewer, at most 263 | median 208, at most 497 |
| Characters of an item from a Chinese source | median 44, 9 in 10 at 73 or fewer, at most 121 | median 64.5, at most 95 |
| `## 事件發生` | median 3, at most 6 | 21, 5, 9 |
| `## 影響股市證據` | median 1, at most 9 | 6, 11, 0 |
| `## 相關標的` | median 1, at most 10 | 8, 15, 1 |
| `## 後續與不同說法` (in 32 of the 71) | median 1.5, at most 6 | 10, 16, 5 |

Measured with a script that reads each file's items: the lines that start with `- ` under a
section other than the market section, without the `- ` and the trailing `[sN]`, counted in
characters, with the item's language taken from its source's `lang`. A section with only a note
counts 0 items.

The front matter grew too (the reviewer measured it first; recounted here):

| | The 71 files | The three of 2026-12-03 |
|---|---|---|
| Title's characters | median 38, 9 in 10 at 63 or fewer, at most 96 | 63, 78, 54 |
| `targets` | median 2, 9 in 10 at 2, at most 3 | 2, 5, 2 |
| `exposure` | median 3, 9 in 10 at 5 or fewer, at most 7 | 7, 9, 5 |
| `tickers` | median 1, 9 in 10 at 4 or fewer, at most 8 | 0, 7, 0 |
| Keyword groups | median 10, 9 in 10 at 16 or fewer, at most 27 | 21, 22, 12 |
| Keyword names' characters together | median 123, 9 in 10 at 195 or fewer, at most 346 | 490, 390, 290 |

The FOMC minutes file wrote the 10-to-2 vote three times, once per source. The stock market file
listed Target's same-store sales, Brent, gold, silver, bitcoin and Samsung. The minutes' view of
asset prices went under `## 影響股市證據`, which format section 2 says is not market evidence.
One publisher was written 中央通訊社 where 41 of the folder's sources write 中央社. The writing
question gives no length and no way to choose, and it says "Each item states one fact, from one
source", which reads as one item per source. The run gave the agent one example file of 8 items,
and the agent still wrote 45, 47 and 15.

Two lookups were made apart and set side by side. Each source below that was reopened for this
feature gives its commit and line.

### 28. The shape stays: one model run per event, the program checks before it writes

- **Decision**: Keep the shape of decision 16, and add the four things that follow (decisions 29
  to 32).
- **Rationale**: The maintainer chose it on 2026-12-03, from the two shapes the lookups found.
  Shape one is one run per item, with the program taking a structured reply:
  `karpathy/hn-time-capsule@ca02ebb:pipeline.py:541-588` and `:591-642`, and
  `grbtm/news-briefing-generator@e487450`. Shape two is an agent that reads the stored files and
  writes the target file itself, checked afterwards:
  `Astro-Han/karpathy-llm-wiki@eafcc77:SKILL.md:39-41` and `:128`;
  `ericblue/curated-post-digest@dc98910:Makefile:181-183`; the loop of one headless run per file in
  Claude Code's best practices (`code.claude.com/docs/en/best-practices.md:552-562`, read
  2026-12-03). The 71 files were written the second way, by two sessions reading pages. The
  lookups found the same remedies for length, choice, names and dates in both shapes. Changing
  the shape does not by itself make a file shorter.
- **Alternatives considered**: An agent with tools to read and write files, one event per run.
  It costs more turns per event, and its checks run after the file is written. The maintainer
  kept the present shape.

### 29. Ceilings in the format, counted by the program, a record over one asked again

- **Decision**: `docs/truth_format.md` gets a table of length ceilings, and the program reads it
  as it reads the table of keys. The ceilings are the size 9 in 10 of the 71 files are within: 11
  items per file; 1,199 characters of all items together, and 498 of the items from Chinese
  sources among them, each item counted in its cited source's language; a title of 63
  characters, 5 exposure words, 16 keyword groups and 195 characters of keyword names together; and the largest the 71 have
  for 3 targets, 8 tickers, and 6, 9, 10 and 6 items in the four sections. One item's length is
  not held. A record over any ceiling gets one reason per ceiling passed, naming the count and
  the ceiling, and goes back once with the other reasons (decision 4). The doc says these are
  ceilings, not targets, and gives the 71's medians beside them.
- **Rationale**: tech-news-digest writes its ceilings into the agent's instructions, has a
  program count them, and sends the agent back until they pass
  (`draco-agent/tech-news-digest@c3aeafb:references/digest-prompt.md:90`, "Mode Policy — Caps,
  Not Quotas"; `:92`, "Trim or drop lower-value material rather than exceed the ceiling. These are
  ceilings, never fill targets"; `:104`, "Never fill with weak items … safety bounds, not targets";
  `:144`, "Fix every error and rerun until passing. A missing/failing validator blocks delivery").
  A number in the prompt alone was not enough here: the one example had 8 items. Claude Code's
  best practices: "If it's a rule that can't bend, turn it into a hook or a deny rule"
  (`best-practices.md:616`). The schema cannot carry the ceilings: a lookup read that Anthropic's
  structured outputs refuse `maxItems` and `maxLength` with an error 400, while OpenAI's strict
  mode takes `maxItems` but not string length (not reopened here). In the format, the ceilings
  reach the agent with the rest of the format, and changing them changes no program (FR-002).
  The front matter is held the same way because it is read too: the keyword groups become one
  search entry per file (`chat_bridge/ingest/service.py:295-297`), so a file with more names
  matches more questions. curated-post-digest bounds its tags the same way: "For each post,
  generate **1-3 tags**" and "Limit to 1-3 tags per post … Don't force 3 tags if 1-2 are
  sufficient" (`ericblue/curated-post-digest@dc98910:agents/weekly_digest_agent.md:101`,
  `:148-150`).
- **Why the 90th percentile, after two runs**: the first version took the 71's largest values.
  In the runs of 2026-12-04 the agent wrote up to the number it was given. The minutes came back
  at 1,902 characters on the first try, against a ceiling of 1,948, where the 71's like file of
  10-28 has 936. A ceiling is the size every new file may reach, so it is set to the size most of
  the 71 have, not to their one longest file.
- **Why per language**: a third round held all items to one 1,199 and wrote three English events
  near their like files, but no Chinese event ran under it. The 71's items from Chinese sources
  come to a median of 295 and a 90th percentile of 498 characters per file (25 files); from other
  sources, 808.5 and 1,378 (48 files). Chinese takes fewer characters for the same fact, so one
  number was 2.4 times the Chinese 90th percentile; the two Taiwan trading days the command wrote
  before any ceiling had 3,649 and 3,414 characters, where the 71's Taiwan trading days of 11-12
  to 11-17 have 207 to 274. So the Chinese items get their own ceiling, the same rule applied to
  them.
- **Why one total as well**: a fourth round held each language apart (Chinese 498, other 1,378).
  The Taiwan day came to 406 Chinese characters, between the 71's Chinese median and 90th
  percentile. But the minutes cited CNA too and came to 1,414 together, more than either ceiling;
  held apart, a file with both kinds of source could reach 1,876, and the command's US events
  mostly have a CNA page. So all items are held to the one total of the third round, 1,199 (the
  71's 90th percentile over all items), and the Chinese items within it to 498. No sum of two
  allowances is left, and nothing new is counted. The cost: 7 of the 71 have more than 1,199
  characters of items, 4 of them Fed events (11-10 Waller and Bowman, 08-28 Warsh, 06-17 and
  07-29 FOMC), and 2 more than 498 of Chinese items (07-17 and 11-06); no new file will be that
  long.
- **Why one item's length is not held**: in the second run the Waller event was refused twice
  for one item, 353 and then 275 characters against 263, and left without a file, both runs
  spent. tech-news-digest gives an item's length in sentences, "Each item gets 2–3 concise
  sentences" (`digest-prompt.md:98`). A lookup read that its validator holds the whole report's
  characters, its items and each section's items, and one line's length only for a one-line
  release note (`scripts/validate-digest.py:322`; not reopened here). The format now says an item
  is one or two short sentences, with the 71's median lengths beside it, and the file's total is
  held.
- **No precedent found for this part**: taking the ceilings from a percentile of the records
  already made. Those are this feature's own numbers, measured as described above.
- **Alternatives considered**: The 71's largest values: the agent wrote up to them. The program
  keeping the first items within a budget and dropping the rest, as one practitioner keeps the
  top-scored articles: no precedent was found on records in sections, and in the second run the
  agent itself, asked again, kept the reporter's reason for the stock move where cutting by
  position would have dropped it. Ceilings only in the prompt: what failed. Ceilings as
  constants in the program: the agent would not see them, and they would not change with the
  format.

### 30. Write what bears on the targets, the most significant first, each fact once

- **Decision**: The writing question says to write only what bears on the collection targets,
  the most significant first, and to write each fact once from its best source (official and
  company sources first, as format section 5 says) when several sources report it. It says to
  put each item under the section that format section 2 gives it. It replaces "Each item states
  one fact, from one source" with "Each item states one fact and cites the one source it is taken
  from".
- **Rationale**: news-briefing-generator: "Write 5-15 sentences depending on information density
  and complexity" and "Organize information by importance (most significant first)"
  (`grbtm/news-briefing-generator@e487450:src/news_briefing_generator/prompt/summarization/article.py:15`,
  `:28`); "Ensure that each sentence presents new information and avoids repeating previously
  stated facts or ideas" (`.../summarization/topic.py:29`). tech-news-digest: "One event has one
  home; combine authoritative corroborating links there … Never repeat an item just to fill a
  different section" (`digest-prompt.md:86`).
- **Alternatives considered**: A separate run that ranks the facts first, as one practitioner
  did: one more run per event.
- **After the run of 2026-12-04**: the files came back at 91% to 95% of the ceiling of the
  items' characters (1,778, 1,856 and 1,852), the minutes' own words on asset prices again
  under `## 影響股市證據`, two items for one price move, exposure words a page mentions in
  passing, and keyword groups that are quoted phrases or hold two things. So the question now
  says what usually goes in and how much: the 71's medians in the table, rarely more than
  their 90th percentiles, as tech-news-digest gives an aim besides its ceilings ("Aim for 3–5
  substantive items per topic when evidence supports them, never a mandatory quota. Each item
  gets 2–3 concise sentences", `digest-prompt.md:98`); a policy document's own words about
  markets under `## 事件發生`, as `2026-11-13-fed-financial-stability-report-ai.md` puts its
  report; items that say the same thing are one; exposure words and tickers the event is
  about; one thing per keyword group (format section 1). A record over a ceiling is also told,
  once, to drop what matters least until it is near the medians (`TRIM`), as tech-news-digest
  says "Trim or drop lower-value material rather than exceed the ceiling" (`:92`); told only
  the ceiling, the agent had cut to just under it.

### 31. Three of the folder's latest files as examples, and the publisher names it uses

- **Decision**: The agent is given the folder's three latest files (by `event_date`, then name)
  between `<examples>` tags, each in `<example>` tags, without the market section and data
  sources of files from before 0.2.0. It is also given the publisher names that the folder's
  files give their page sources (`s` ids), each once, without what follows 「（」. The writing
  question says to write the site's name as the list writes it, followed in 「（）」 by what the
  source's author or the byline in its text shows, as the examples do: the reporters
  (中央社（記者某某）, which CNA's text gives in its dateline), or for a story a site carries from a
  wire, the wire and its reporters; with neither, the name alone. Both are read once per run, as
  the one example was.
- **Rationale**: "Include 3–5 examples for best results", examples "Relevant" and "Diverse", and
  "multiple examples in `<examples>` tags"
  (`platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices.md:84-94`,
  read 2026-12-03). tech-news-digest reads its recent reports before it writes
  (`digest-prompt.md:39`). curated-post-digest gives the agent the names already in use, so that
  it does not make new ones: "follow these guidelines to avoid tag proliferation" and "Only
  create new tags when content is very specific, novel, or cannot be categorized using existing
  …" (`ericblue/curated-post-digest@dc98910:agents/weekly_digest_agent.md:101`, `:110`). Three is
  the low end of Anthropic's range. The three latest files today, as given to the agent, are
  1,923, 957 and 2,202 characters long, with 7, 5 and 8 items. Once this command has written files
  into the folder, the next run's three examples are files it wrote itself; the ceilings keep
  them within the 71's range. The folder's page sources today use 51 publisher names, about 780
  characters one per line. Of the 71 files' 111 page sources, 86 write something after 「（」:
  37 of the 40 CNA sources the reporter (中央社（記者某某）); the sites that carry a wire's story
  the wire and often its reporters (「WIS（Associated Press，Stan Choe）」); a company's filing its
  form (「TSMC（SEC Form 6-K）」).
- **No precedent found for this part**: a fixed list of publisher names. The list is the tag
  precedent applied to publishers. Choosing examples that resemble the event was not found
  either, so the latest are taken. A lookup reported that examples can be copied into the output
  as if they were input (langextract README, not reopened); the check that each passage is in its
  page refuses an item taken from an example.
- **Alternatives considered**: Five examples: two more files in every run. All the
  folder's publisher values, with the reporter after 「（」: about 4,500 characters, most of them
  reporters' names.

### 32. An event with nothing on the targets is not written; `published` stays the page's own

- **Decision**: The record has `no_material`: null, or the reason the pages hold nothing on the
  collection targets. With a reason and no item, no file is written, the run names the event
  with the reason and its page addresses, and its stored folder is removed, as for an event the
  folder has. A reason beside items says two things, so the record is refused and asked again.
  `published` stays the date the page's markup gives (decision 9).
- **Rationale**: "No material — adds no knowledge beyond what the wiki already holds. Keep the raw
  file, log it (see Post-Ingest), and stop. Do not force an article out of a thin source"
  (`Astro-Han/karpathy-llm-wiki@eafcc77:SKILL.md:71`). Here what was collected is removed once an
  event is done (decision 17), and the run's lines are the log. (The USTR agricultural working
  group meeting of 11-25 was first taken for such an event. The run of 2026-12-04 wrote it as a
  background event under target 3, as the 71 write 2026-11-09 and 2026-09-25, both China files
  with no market reaction; that reading stands.) On `published`: of the 120 pages stored on
  2026-12-03, 32 show their markup's date in the text the program keeps (CNA 27 of 33, CNBC 3 of 24, Focus Taiwan, UDN, Al Jazeera,
  cnyes and the Star-Advertiser none). A date the agent had to find in that text would make most
  dates `unknown`, which format section 1 allows only when no date is found. The live pages give
  the evening before their trading day, and two BEA pages give 2026-02-12. These dates come from
  the collecting step, so its fix handles them (T041). htmldate's latest-date setting gives the
  same dates for them (measured on 2026-12-03). What the pages hold, read on 2026-12-03: the CNBC
  live page of 11-18 is a `LiveBlogPosting` in its JSON-LD, with `coverageStartTime`
  2026-11-17T23:04:13+0000 and `coverageEndTime` 2026-11-18T21:00:46+0000; the BEA GDP page gives
  "EMBARGOED UNTIL RELEASE AT 8:30 a.m. EST, Wednesday, November 25, 2026" in a release-date field
  that the extracted text leaves out. htmldate 1.11.0 reads `datePublished`, `dateCreated` and
  `dateModified`; trafilatura 2.4.0 reads a `LiveBlogPosting` only for its updates
  (`json_metadata.py:297-300`). Who dates a live page by its coverage, and how others read a date
  that only such a field gives, is looked up before T041 is written.
- **Alternatives considered**: Keeping an event with no material stored: every later run would
  ask again, at the cost of a run each time. The run names its page addresses instead, so that
  an event the agent dropped wrongly comes back with `collect <address> …` (one sorting run)
  rather than another search of the channels. The agent writing `published` with the passage
  that dates it: refused for the measure above.

### 33. Each page keeps its author, and the agent sees it

- **Decision**: `collect` keeps each page's `author` as trafilatura's metadata gives it, or none,
  in `event.json` beside the page's title, site and date. `truth` gives it to the agent as an
  `author` attribute of the page's source tag. A page stored before this has none.
- **Rationale**: Format section 5 writes a site that carries a wire's story as 「轉載站（原通訊社）」,
  and 26 of the 71 files' sources are written so. The text the program keeps leaves the byline
  out, so the agent wrote the Star-Advertiser's Reuters story as "Honolulu Star-Advertiser". On
  2026-12-03 the installed trafilatura 2.4.0 gave that page `author` "Reuters", `sitename`
  "Honolulu Star-Advertiser", and the CNBC live page its three reporters. trafilatura drops a
  one-word author from meta tags, then lets the JSON-LD set it again
  (`trafilatura/metadata.py:595-596`, `:598-602`); "Reuters" came that way. The author is a field
  of the `Document` the same call already returns (`settings.py:239`), so no request and no
  package is added.
- **Alternatives considered**: Telling the agent the wires each site carries: the channel list's
  notes say it for one site only, and a page says it for itself.

## Decisions of 2026-12-04, before the run to 12-01

### 34. Key events only, at most three pages each

- **Decision**: The search asks only for the key events: those that moved the stock markets or
  changed what they expect (a central bank decision or its minutes, a sharp market move, a
  company's results or action that moved its shares, a tariff or export rule). An ordinary
  market day, a preview or a comment is not one; most days have none. Each event gets at most
  `sources` pages from the format's table (3): the official or company page, a Reuters story on
  a channel that carries Reuters, then the page that adds most. `collect` keeps no more than
  that, and a record citing more is refused.
- **Rationale**: The maintainer: find three sources including Reuters and an authority, do not
  stuff every page in, and collect only what had a real effect, not an event a day. The 71
  files cite 1 page in 43 of them, 3 or fewer in 9 of 10, 5 at most; the 33 events stored on
  2026-12-03 had a median of 3 pages and up to 11, most of them daily market wraps.

### 35. A page's date is not taken from before the collection window

- **Decision**: From the channels, `collect` passes htmldate's `min_date`, the window's start,
  through trafilatura's `date_extraction_params`. A page dated before it gets another date the
  page gives, or none. From addresses there is no window, so there is no bound.
- **Rationale**: The maintainer: a page's date is the report's own date, so a live page keeps
  the date it was first published. The BEA release page has no dated markup; htmldate guessed
  2026-02-12, and with `min_date` 2026-11-17 it gives 2026-11-25, the date the page shows
  (measured on the saved page, 2026-12-04). Bounding by a window has precedents: Media Cloud
  passes `max_date` and a caller's default date to `find_date`, and the news-please Common
  Crawl example filters by a start and end date (a lookup read them; not reopened). No project
  was found passing `min_date` itself.

### 36. After the run to 12-01: `www.`, Reuters kept, three asks

- **Decision**: A page whose host is its channel's site without `www.` (aljazeera.com for
  www.aljazeera.com) is on that site. The search looks for a Reuters story on the channel that
  carries Reuters for every event, and keeps it even when another page reports the same thing;
  other repeats are still left out. A record that fails the checks is asked for up to three times.
- **Rationale**: In the run to 12-01 three pages written without `www.` were dropped, and with
  them the GDP revision of 11-25. No page was a Reuters story, though the channel that carries
  Reuters had four on these days in the run of 12-03 (11-18, 11-23, 11-25 and 11-27); the
  search was told to leave out pages that repeat another, and a Reuters market wrap repeats the
  day's other reports. The maintainer asked for three sources including Reuters. The Taiwan
  day of 11-30 came back at 604 and then 514 Chinese characters against 498 and was not
  written; tech-news-digest has its agent "Fix every error and rerun until passing"
  (`digest-prompt.md:144`), here bounded at three asks.

## Not verified

- langextract issue 289 and the AWS post were reported by lookups and not reopened here.
- Whether several `claude -p` or `codex exec` runs at once meet the subscription's rate limits: a
  lookup reported a blog post and an issue that hit limits at three to five; not reopened.
- No project read combines a fixed target list, quote checks and an agent CLI; the combination is
  this feature's.

## Runs

### The run again, after decision 36 (2026-12-04, with the maintainer's consent)

- `collect --until 2026-12-01`: 415 seconds, one search run, 19 key events; no page was left
  out for `www.`; the BEA release was stored, dated 2026-11-25. One page was a Reuters story
  (11-23), though the search was told to look for one for every event.
- `truth`: 627 seconds, 33 runs; 18 files written. USTR's tariffs of 11-25 were refused three
  times (2,265, 1,513 and 1,237 characters against 1,199) and not written.
- The reviewer took 16 of the 18. Two Taiwan days were thin: 11-25 had one item from a Focus
  Taiwan brief, and 11-30 two items with no reason given. The command adds to what the folder
  has and does not write an event again, so the two runs were put together as two runs would
  leave them: the 16, the 11-30 Taiwan day as it is, and six files of the first run that the
  reviewer had read (Waller and Williams, USTR's tariffs, NVIDIA's export controls and the US
  close of 11-30, and the fuller Taiwan day of 11-25), with that day's three recorded
  conversions; 23 files. One publisher written `Focus Taiwan - CNA English News` was made
  `Focus Taiwan（CNA）`.
- 34 model runs; with the run to 12-01, 59.

### The run to 12-01 (2026-12-04, with the maintainer's consent)

- `collect --until 2026-12-01`: 291 seconds, one search run, 13 key events stored with 1 to 3
  pages each. Four pages were left out because the agent wrote them without `www.`
  (aljazeera.com twice, bea.gov), so the GDP revision of 11-25 was not stored; no page was a
  Reuters story.
- `collect` with the BEA page's address: 28 seconds, one sorting run; the agent took the release
  to bear on no target and noted its date, 2026-02-12, did not fit the page (no bound from
  addresses).
- `truth` into `data/truth`: 427 seconds, 23 runs. Ten events were refused once for a ceiling,
  three written on the first try; 12 files written. The Taiwan day of 11-30 was refused twice
  (604 and then 514 Chinese characters, against 498) and stays stored.
- 25 model runs in all.

The length fix took five real runs on 2026-12-04, each with the maintainer's consent: 9, 6, 5, 3
and 4 model runs, 27 in all.

### The fifth real run of the length fix (2026-12-04, with the maintainer's consent)

All items held to 1,199 characters together, the items from Chinese sources among them to 498.
`truth --into` a copy of `data/truth` with the same two events as the fourth run: 299 seconds,
four runs, exit code 0. The minutes were refused once (2,441 characters of items, 304 of keyword
names) and written at 7 items, 1,020 characters (964 from English sources, 56 from CNA; the 71's
like file has 936). The Taiwan day was refused once at 519 Chinese characters and written at 8
items, 443 characters. The reviewer released the fix: 7 quoted spans and 12 numbers of the
minutes, and the Taiwan day's 20 numbers (3 of them recorded conversions), are in their stored
pages; the minutes' words on markets are under `## 事件發生`. Noted, not held: the Taiwan day
lists no ticker, because the CNA page names companies, not their codes.

### The fourth real run of the length fix (2026-12-04, with the maintainer's consent)

Each language held apart: Chinese items 498, other items 1,378. `truth --into` a copy of
`data/truth` with the Taiwan trading day of 11-18 (three CNA pages and one Focus Taiwan page,
stored on 2026-12-03) and the FOMC minutes: 295 seconds, three runs, exit code 0. The minutes
were written on the first try: 9 items, 1,280 characters from English sources and 134 from a
CNA page, 1,414 together. The Taiwan day was refused once at 526 Chinese characters and written
at 8 items, 406 characters, citing one CNA page (the 71's Taiwan days of 11-12, 11-13, 11-16 and
11-17 have 5 or 6 items and 207 to 274 characters). The reviewer took the Taiwan day; the
minutes showed the sum of the two allowances, and the change after it is in decision 29.

### The third real run of the length fix (2026-12-04, with the maintainer's consent)

Ceilings at the 71's 90th percentile, 1,199 characters of items for any language, no ceiling on
one item. `truth --into` a copy of `data/truth` with the three 11-18 events: 484 seconds, five
runs, exit code 0. The minutes were written on the first try; the stock market and Waller were
refused once (1,930 and 1,904 characters, Waller's keyword names 235) and written when asked
again. 8, 7 and 7 items; 1,163, 1,081 and 1,082 characters (the 71's like files have 936, 1,056
and 1,512); keyword names 178, 132 and 118. The reviewer took the three files; 29 quoted spans
and 33 numbers are in their stored pages. Not released, because no Chinese event had run under a
ceiling that is 2.4 times the Chinese 90th percentile; the change after it is in decision 29.

### The second real run of the length fix (2026-12-04, with the maintainer's consent)

Ceilings at the 71's largest values, the prompt with the medians as an aim, and `TRIM`.
`truth --into` a copy of `data/truth`: 446 seconds, six runs, exit code 1.

- The CNA baseball story of 12-02: one run, no material, named with its address.
- The minutes: written on the first try, 10 items, 1,902 characters (the 71's like file has 936).
  The minutes' words on markets were no longer under `## 影響股市證據`.
- The stock market: refused once at 2,684 characters with `TRIM`, then written at 8 items, 1,182
  characters (the 71's like file has 1,056), the reporter's reason kept, one item for the price
  move.
- Waller: refused twice for one item of 353 and then 275 characters, against 263; not written.
- The changes after it are in decision 29.

### The first real run of the length fix (2026-12-04, with the maintainer's consent)

With `CHAT_BRIDGE_LOCAL_DATA` set to a separate folder and `--into` a copy of `data/truth`:

- `collect` with the nine page addresses of the three 11-18 events: 81 seconds, one sorting
  run, the same three events and folder names as on 2026-12-03. The pages' authors: Reuters for
  the Star-Advertiser page, the reporters for the CNA and CNBC pages, none for the Fed's two
  pages and the CNBC video page.
- The USTR agricultural meeting's stored folder copied in. `truth`: 519 seconds, eight runs.
  Each of the four events was refused once for length and written when asked again.
- The three 11-18 files: 11, 11 and 10 items; 1,778, 1,856 and 1,852 characters of items; an
  English item's median 193.5; titles 71, 64, 64; keyword names 319, 212, 219 characters. Every
  value is within the ceilings, and most lie between the 71's 90th percentile and their largest.
  The publishers carry the wire and the reporters: `Honolulu Star-Advertiser（Reuters）`,
  `中央社（編譯徐睿承）`, `CNBC（Jeff Cox）`.
- The reviewer's check: 49 quoted spans and 44 numbers all in their stored pages. Not released:
  the lengths sit near the ceilings, the minutes' words again under `## 影響股市證據` while the
  minutes' view of AI as a source of inflation was left out, two items for one price move, and
  exposure words and keyword groups beyond what the event is about. The changes after it are in
  decision 30.

### The smallest real run of the second version (2026-11-27, with the maintainer's consent)

In a separate local data folder and into a copy of `data/truth` (71 files), with the maintainer's
logged-in Claude Code:

- `uv run chat-bridge collect https://www.cna.com.tw/news/afe/202611250161.aspx https://focustaiwan.tw/business/202611250017 https://www.federalreserve.gov/newsevents/pressreleases/monetary20261118a.htm`:
  from 12:01:12, 41 seconds, exit 0. The three pages were read, and one sorting run made two
  events: the TAIEX's fall of 2026-11-25 from the two CNA pages (Chinese and English), and the
  Fed's release of the October FOMC minutes on 2026-11-18 from one page. Both were stored.
- `uv run chat-bridge truth --limit 3 --into <the copy>`: from 12:02:01, 208 seconds, exit 0. The
  two events ran at once (different dates). The 2026-11-25 record was refused once (影響股市證據
  item 6 was not in s2's language: an English item with a Chinese name) and written when asked
  again; one conversion, 新台幣1兆1881.99億元 to NT$1.188199 trillion. Files: 2 written, 0 already
  there, 0 not written. Four runs of Claude Code in all: sorting, writing twice, writing again.
- `local_data/collected/` was gone after the run; the repository did not change.
- The reviewer checked each item of both files (30 and 4) against the stored text: each holds,
  and each quoted phrase is the source's. Beside the 71: the same keys in the same order, sources,
  sections, notes of empty sections, market section, closing line and the space before `[sN]`.
  The three differences are decisions 23 to 25.
- The 2026-11-25 file aligns its market section by date; its US next-day column is empty
  (Thanksgiving on 2026-11-26; 2026-11-27 had not closed).
- Not run: the search for events on the channels in the second version; Codex.

### The smallest real run (2026-11-26, with the maintainer's consent)

`uv run chat-bridge collect https://www.federalreserve.gov/newsevents/pressreleases/monetary20261124a.htm --into <a copy of data/truth>`,
with the maintainer's logged-in Claude Code, 16:34:54 to 16:36:32, 98 seconds, exit 0:

- One page read; the sorting run made it one event of 2026-11-24 (the Board's discount rate
  minutes of October 19 and 28).
- The first record failed the second reader on one of 6 statements: an item gave the release date
  and time, which the passage it cited did not hold ("only says 'on Tuesday'"). The record was
  written again with the reason, and all 7 statements of the second one were supported. Five runs
  of Claude Code in all: sorting, writing, checking, writing, checking.
- One file written, `2026-11-24-fed-board-discount-rate-minutes-october-2026.md`: the front matter
  in the sample files' order, `event_time` 2026-11-24T14:00:00-05:00 from "For release at 2:00
  p.m. EST", four items from the release, a note in each of 影響股市證據 and 相關標的, the market
  section (US day 0 on 2026-11-24 with the note that the event fell in that session; Taiwan on
  2026-11-25; 0050 and 006208 of 2026-11-25 from FinMind), and the significance line.
- Beside the earlier `2026-10-28-fomc-holds-rate-two-dissents.md`: the same keys in the same order,
  the same sections and closing line; that file has two sources (the Fed and AP), this one the
  single page it was given. It writes `event_time`, which the earlier files do not have, quoted
  (`"2026-11-24T14:00:00-05:00"`), as a value YAML would read as a time.
- The working tree did not change: no conversion, nothing in the repository written.
- Not run: the search for events on the channels; Codex.

### The maintainer's run of the first version (2026-11-26, about 17:00 to 17:35)

`uv run chat-bridge collect`, from the channels into `data/truth`, as reported by the reviewer from
the terminal the maintainer pasted: the search finished within its limit and found 30 events; after
about half an hour the run was at "Event 3 of 30", and two files of 2026-11-17 had been written
(17:32:27 and 17:33:19). Each event read its pages, then waited for its model runs, before the next
event began; this run is why the two steps were separated (decisions 15 to 22). The search for
events is not run again for the second version: this run showed it working.
