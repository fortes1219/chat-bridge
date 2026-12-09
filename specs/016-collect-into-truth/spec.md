# Feature Specification: Collect makes truth files as the 71 were made

**Feature Branch**: `016-collect-into-truth` (feature directory; no git branch is tied to it)

**Created**: 2026-11-26

**Status**: Draft (revised after the first full run)

**Input**: User description: "What `collect` brings back must be made the way the files in `data/truth` were made, and be written there: anything else is of no use. The agent goes to the channels; the maintainer ingests with his own command." After the first full run: "Collecting is one thing and making truth is another: the articles are collected and stored first, and the stored material is given to the model afterwards to make the truth files. Once they are made, what was collected is cleared, so no rubbish is left in the project."

## What changed after the first full run

The first version did each event from start to end before the next: read its pages, ask the model
to write, ask it again to check, then go on to the next event, with the events found kept only in
memory. A stopped run had to search again, and every event waited for the one before it.

This version has two steps, as pipelines that first fetch and then hand stored material to a model
are built (research decision 15):

1. **Collecting** finds the events and reads their pages, and stores each event with its pages'
   text in `local_data/collected/`. No model writes anything; no truth file is made.
2. **Making truth files** reads only the stored events and makes each into a file in `data/truth`.
   It reads no web page. Once an event is a file, or the folder already has it, what was collected
   for it is removed; when all are made, nothing is left in `local_data/collected/`.

The second reader of the first version (a second model run checking each item) is removed: no news
collector in either lookup checks its items with a second model run, and it doubled the model runs
of every event. The program's checks stay, and so does the one more ask with the reasons. The items
of a file are checked against their sources by the reviewer before the file is committed, as the
71 were.

## What changed after the check of 2026-12-03

The first three files made for 11-18 to 12-01 had every item grounded in its page, but they were
not written as the 71 were. They had 45, 47 and 15 items, where the 71 have 6 at the median and 19
at most. Each English item was about twice as long. The same fact was written once per source,
and a policy document's view of asset prices went under the market evidence. One publisher was
named unlike the folder's files. The writing question gave no length and no way to choose, and the
one example file (8 items) did not hold the agent to it. The maintainer kept the shape — one model
run per event, the program checking before it writes — after two lookups of how others make such
records (research decision 28). This version adds what those pipelines add:

1. The format gives ceilings measured from the 71: items per file and per section, and the items'
   characters together; and for the front matter, the title's characters, the targets, exposure
   words and tickers, the keyword groups and their characters. They are ceilings, not targets. The writing
   question says to write only what bears on the targets, the most significant first, and each
   fact once, from its best source.
2. The program counts them. A record over a ceiling goes back to the agent once with the reasons,
   as a record that fails any check does.
3. The agent is shown the folder's three latest files instead of one, and the publisher names the
   folder's files already use.
4. An event whose pages hold nothing on the targets is not written. The agent says so with the
   reason, the run names the event, and what was collected for it is removed.
5. Each page keeps its byline as the page's markup gives it, and the agent is shown it, so a site
   that carries a wire's story can be written 「site（wire）」 as format section 5 asks (research
   decision 33).

A page's `published` stays the date the page's own markup gives. Only 32 of the 120 pages
collected on 2026-12-03 show their date in the text the program keeps, so a date the agent had to
find in that text would turn most known dates into `unknown`. The live pages and the two BEA pages
whose markup gives another day than the page shows are the next task (T041), after a lookup
(research decision 32). Until it is in, no file of 11-18 to 12-01 is handed to the maintainer.

## The names (shown to the maintainer on 2026-11-26; he did not object)

| What | Name | Where it comes from |
|---|---|---|
| The command that collects and stores | `uv run chat-bridge collect` | kept; the maintainer named it |
| The command that makes truth files from what was collected | `uv run chat-bridge truth` | the maintainer's own words 「產生truth」「整理成Truth」; the precedent's stage names are verbs (`fetch`, `analyze`: karpathy/hn-time-capsule README:46-48) |
| Where collected events are stored | `local_data/collected/` | the folder the maintainer agreed to on 2026-11-26 |
| One folder per event | `local_data/collected/<event_date>-<12 hex>/`, the hex from the event's page addresses | one folder per item, `data/<date>/<item_id>/` (hn-time-capsule README:59-71) |
| In it | `event.json` (the event and each page's address, title, site, date), `s1.txt`, `s2.txt`, … (each page's text) | `meta.json`, `article.txt` (hn-time-capsule README:64-66) |
| Do only the first N stored events | `truth --limit N` | `--limit` "Limit number of articles (for testing)" (hn-time-capsule pipeline.py:1451) |
| How many model runs at once | `truth --workers N`, default 5 | `--workers` (hn-time-capsule pipeline.py:1453); 5 as the default of news-briefing-generator (article_summarization.py:57), NeMo Curator (llm_client.py:85) and hn-time-capsule's function (pipeline.py:591) |
| Up to which date | `collect --until YYYY-MM-DD` | kept |
| Which folder the files go to | `truth --into FOLDER`, default `data/truth` | kept (it was `collect --into`) |

`uv run chat-bridge collect <news file or folder>`, which writes a news file's market section, is
unchanged.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The channels' events are collected and stored (Priority: P1)

**Acceptance Scenarios**:

1. **Given** the channels and the latest event date among the files in `data/truth`, **When** the person runs `uv run chat-bridge collect`, **Then** the agent is asked once for the events on the collection targets from that date (to `--until` when given), with their source pages on the channels, and told the events `data/truth` already has and the events already stored in `local_data/collected/` from that date, so a second `collect` does not find and read them again.
2. **Given** the events it names, **Then** each event's pages are read under robots.txt, each page that moved off its channel's site is left out and named, and each event with at least one page read is stored as a folder in `local_data/collected/`; nothing in `data/truth` changes and no model writes a record.
3. **Given** an event already stored (the same pages), **Then** its pages are not read again.
4. **Given** a run, **Then** it prints which agent it asked, each event found ("Event i of N"), each page read or left out, each event stored, and ends with the command that makes the truth files.
5. **Given** a search past its limit, **Then** nothing is stored and the message says to ask for fewer days with `--until` or to turn channels off.

### User Story 2 - Web addresses are collected and stored (Priority: P2)

**Acceptance Scenarios**:

1. **Given** the addresses of article pages or feeds, **When** `uv run chat-bridge collect <address> …` runs, **Then** each page (each feed item's page) is read, the agent with no tool sorts them into events on the collection targets, each event is stored as in User Story 1, and pages that bear on no target are named and not stored.

### User Story 3 - Stored events become truth files (Priority: P1)

**Acceptance Scenarios**:

1. **Given** stored events, **When** the person runs `uv run chat-bridge truth`, **Then** each is made into one file in `data/truth` (or `--into`) in the format of `docs/truth_format.md`, from its stored pages only; no web page is read (the daily closes for the market section are).
2. **Given** an event, **Then** the model is run once with no tool and answers with a record; the program's checks of the first version apply (passage in its stored page, source language, exposure words, targets, markets, numbers with 萬, 億, 兆 or 碼, conversions); when they fail, the model is asked once more with the reasons, and when they fail again the event is not written, named with its reasons, kept, and tried again on the next run; each try uses the person's subscription again, and the run's last lines list the events kept.
3. **Given** an event whose pages are all cited by a file in the folder, or that the model, shown the folder's files of its date, names as one of them, **Then** no file is written.
4. **Given** an event made into a file, or that the folder has (scenario 3), **Then** its folder in `local_data/collected/` is removed; when every stored event is done, `local_data/collected/` is gone. Only a folder under `local_data/collected/` that this command stored (its name and its `event.json`) is ever removed. With `--into` another folder the stored events are removed the same way, so making them for `data/truth` afterwards needs another `collect`.
5. **Given** a run stopped part way, **When** it is run again, **Then** the events made are not made again (they are no longer stored), no half file is in the folder, and nothing is collected or searched again.
6. **Given** `--limit 3`, **Then** only the first three stored events are made.
7. **Given** `--workers N`, **Then** at most N model runs are under way at once; the default is 5. Events of one date are made one after another, so each is shown the files the ones before it wrote (scenario 3); events of different dates run at once. Events that end together do not tread on each other: each file gets its own name, and the list of the folder's events and the record of conversions are each changed by one event at a time.
8. **Given** Ctrl+C while model runs are under way, **Then** every one of them stops with every process it started, no half file is left, and the events not finished stay stored for the next run.
9. **Given** a run, **Then** it prints each event's lines tagged with its number, and "Event i of N" with the file written or the reasons it was not as each ends, and ends with `uv run chat-bridge ingest <folder>` when a file was written.

### User Story 4 - What the agent may do (Priority: P1)

**Acceptance Scenarios**:

1. **Given** the search for events, **Then** the agent is started as feature 015 starts it (web search and web reading; Claude Code reads only on the channels' sites).
2. **Given** the sorting of given pages and the writing of an event, **Then** the agent is started with no tool, given the pages' text as data, and answers in a JSON schema; the program writes every file.

## Requirements *(mandatory)*

- **FR-001**: One truth file per event, named `YYYY-MM-DD-<short English name>.md` as section 1 names files, written into `data/truth` (another folder with `truth --into`); a name already taken gets a number.
- **FR-002**: The format, the exposure words and the collection targets are read from `docs/truth_format.md` and `docs/exposure_vocabulary.md` and given to the agent; the markets come from `data/market_series.json`. Changing the targets, the exposure words, the section headings, the markets or the rules the agent follows changes what is collected without changing the program; the front matter keys are the program's, and a format that lists another key stops the command.
- **FR-003**: Each item carries its source id and the passage of that source it rests on; the program finds the passage in the stored text of that page (spaces aside) before the file is written; the passage is not written into the file.
- **FR-003b**: A record that fails a check of FR-003 or FR-004 goes back to the model once, with the reasons; the new record is checked again, and when it fails, the event is not written and stays stored for the next run.
- **FR-004**: A quantity written with 萬, 億, 兆 or 碼 right after an Arabic or Chinese numeral, in the title or an item, refuses the record; names and set phrases without a numeral before those characters pass. The conversions the agent lists are added to `tests/data/number_conversions.md` when the files go to `data/truth` (shown in the terminal when they go to another folder), a row already there not added again; each one's original is in its source's page and its result in the title or an item.
- **FR-005**: The source rules of section 5 are followed when collecting: official and company sources first; only pages on the channels' sites, which hold no site whose robots file or terms forbid automated reading, checked again at the address a page is read at after any redirect; robots.txt followed when a page is read, and that of the site a page redirects to; a site that carries a wire's story named as `site（wire）` in `publisher`; every fact from a page the command opened, so a feed item whose page cannot be read is named and not used. Making truth files reads no web page.
- **FR-006**: The market section of each new file is written by feature 013's code.
- **FR-007**: Neither command ingests; both READMEs give the three commands in order (`collect`, `truth`, `ingest`), say where collected events are stored and that they are removed once made, how many model runs of the person's subscription the commands use and how many at once, and that an event not written is tried again, at that cost, on every later `truth` run.
- **FR-008**: The collected-page files of feature 013 are not written; the auto-ingest of feature 015 is removed; the second model run of the first version (its FR-003a) is removed.
- **FR-009**: Model runs: `collect` from the channels, 1 (the search); `collect` from addresses, 1 (the sorting); `truth`, 1 per stored event, 2 when its first record fails the checks; at most `--workers` at once. Requests: one per page and per site's robots.txt, spaced per site, all in `collect`.
- **FR-010**: A stored event is the event's date, line and asked dates, and for each page its address asked, address read, title, site, date and text; it is written whole (beside its name, then renamed), and an event with the same pages is not stored twice.
- **FR-011**: `docs/truth_format.md` gives the length ceilings in a table of their own: the title's characters; the targets, exposure words and tickers; the keyword groups and their names' characters together; items per file; the characters of all items together, and of the items from Chinese sources among them (each item counted in its cited source's language); and items per section. The numbers are the size 9 in 10 of the 71 files are within (their 90th percentile; for the Chinese items, of the files with such items), and the largest for the targets, the tickers and each section's items. One item's length is not held; the format says an item is one or two short sentences. A format without the table stops the command. Characters are counted on an item as the agent writes it, without its `[sN]`.
- **FR-012**: A record over a ceiling is refused, with one reason for each ceiling it passes that names the count and the ceiling, and asked for again once (FR-003b).
- **FR-013**: The agent is given the folder's three latest files as examples (fewer when the folder has fewer), without the market section and data sources that files from before 0.2.0 have, and the publisher names the folder's files give their page sources, each once, without what follows 「（」.
- **FR-014**: A record may say that the event's pages hold nothing on the collection targets (`no_material`, with the reason, and no item). No file is written; the run names the event with the reason and its page addresses, apart from those not written, and its stored folder is removed as for an event the folder has. A reason given beside items is refused and asked again (FR-003b).
- **FR-015**: `collect` keeps each page's author as trafilatura's metadata gives it (none when it gives none) with the page in `event.json`, and `truth` gives it to the agent in the page's source tag. A page stored before this has no author.

## Success Criteria *(mandatory)*

- **SC-001**: With saved pages and a stand-in agent, `collect` stores an event with two pages, and `truth` makes it into one file in the format of `docs/truth_format.md`, section by section, from the stored text, and removes what was stored.
- **SC-002**: Stand-in records that break each check are asked again once and then not written, and the event stays stored; 兆豐金 in an item passes.
- **SC-003**: A `truth` run stopped while two runs are under way ends both, leaves no half file and keeps every unfinished event stored; run again, it makes them and leaves `local_data/collected/` empty.
- **SC-004**: With `--workers 2` and stand-in runs that wait, no more than two are under way at once; events of the same date and name get different names.
- **SC-005**: Only folders this command stored under `local_data/collected/` are removed; another folder is refused and left as it is.
- **SC-006**: The smallest real run, with the maintainer's consent, through the commands he types, in a separate local data folder and into a copy of `data/truth`: `collect <three article addresses>` (one sorting run), then `truth --limit 3` (three to six runs); the three files checked against `docs/truth_format.md` and their stored pages, set beside earlier files; `local_data/collected/` empty afterwards; the seconds of each command and the terminal output kept. The search for events is not run again in the new structure: the maintainer's own run of the first version reached it and found 30 events within its limit (research, Runs).

- **SC-007**: With stand-in records, each of these is asked again once with its reason and then not written: 12 items; 7 items under `## 事件發生`; items of 1,200 characters together; items from Chinese sources of 499 characters together; a title of 64 characters; 4 targets; 6 exposure words; 9 tickers; 17 keyword groups; keyword names of 196 characters together; `no_material` beside items. A record at every ceiling is written, and so is one with a single item of 353 characters. A `no_material` record with no item writes no file, and its stored event is removed and named with its page addresses.
- **SC-008**: The smallest real run of this version, with the maintainer's consent, through the commands he types, with `CHAT_BRIDGE_LOCAL_DATA` set to a separate folder and `--into` a copy of `data/truth`. `uv run chat-bridge collect` with the nine page addresses of the three 11-18 events written on 2026-12-03 (one sorting run) reads them again with their authors. The stored folder of the USTR agricultural working group meeting of 11-25 is copied in from the copies kept. `uv run chat-bridge truth` then makes them: four to eight runs, so five to nine in all. (Run on 2026-12-04; the meeting was written as a background event, as the 71's 11-09 and 09-25 China files are, so it does not test `no_material`; research, Runs.) The second round makes the three 11-18 events again from their stored pages, and one stored page that bears on no target (a CNA baseball story of 12-02, stored with the program's own reader), which is not written, as no material: four to eight runs (run on 2026-12-04; research, Runs). The third round, with the ceilings at the 71's 90th percentile and no ceiling on one item, makes the three 11-18 events again: three to six runs, and each of them is written (run on 2026-12-04). The fourth round, with the items' characters held per language, makes a Taiwan trading day of 11-18 from mostly Chinese pages, set beside the 71's Taiwan trading days of 11-12 to 11-17, and the FOMC minutes again: two to four runs (run on 2026-12-04). The fifth round, with all items held to one total and the Chinese items to their own ceiling within it, makes the same two events: two to four runs; the Taiwan day is within 498 Chinese characters, and the minutes within the total. Each file is within every ceiling and is set beside the one written before and beside the 71. The run records where each file falls against the 71's medians, 90th percentiles and largest values, for every ceiling of the table (the title, targets, exposure words, tickers, keyword groups and their characters, items, characters and items per section); how each source's `publisher` is written beside the 71's; which events were asked again and for which ceilings; the seconds of each command; and the terminal output.

## Not done

- Nothing the 71 files have is left out. The second model run is removed for the reasons above; the reviewer checks each item against its source before a commit, as was done for the 71.
- A keyword group that holds two things: research decision 25.
