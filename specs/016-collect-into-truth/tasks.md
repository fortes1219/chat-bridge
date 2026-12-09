---
description: "Task list for collect making truth files"
---

# Tasks: Collect makes truth files as the 71 were made

**Input**: Design documents from `specs/016-collect-into-truth/`

**Prerequisites**: plan.md, spec.md, research.md (with its `## Packages` and `## Advisories`)

**Tests**: Fast tests use stand-in agents, stand-in pages and stand-in closes, and reach no network
and start no program. The smallest real run starts the person's own program, only with the
maintainer's consent.

One commit the maintainer makes, after the checks.

- [x] T001 `chat_bridge/collect/rules.py`: the targets, headings, keys and exposure words read from the two docs, the markets from `data/market_series.json`; a doc that yields none stops the command (FR-002).
- [x] T002 `chat_bridge/collect/pages.py`: pages and feed items read into plain text with title, site and date; no file written; an item whose page cannot be read is named (FR-005, FR-008).
- [x] T003 `chat_bridge/collect/truth_files.py`: the folder's files from the start date (dates, titles, cited pages), the file name, a record written in the 71 files' layout; a test writes the front matter of sample files from their own values and gets their bytes (FR-001).
- [x] T004 `chat_bridge/collect/record.py`, `writing_prompt.md`: the schema built from the rules, the writing question, and each check of User Story 1 scenario 5 (FR-003, FR-004).
- [x] T005 `chat_bridge/collect/checking.py`, `checking_prompt.md`: the second reader's question and its answer read; one rejected item refuses the file (FR-003a).
- [x] T006 `chat_bridge/collect/channels.py`, `channels_prompt.md`: events with source pages from the channels, the start date from the folder, `--until`, the folder's events given (User Story 1 scenario 1, User Story 3).
- [x] T007 `chat_bridge/collect/grouping.py`, `grouping_prompt.md`: given pages sorted into events, pages that bear on none named (User Story 2).
- [x] T008 `chat_bridge/collect/truth.py`: one event from pages to a file: write, check, second reader, market section from the closes read once, into the folder, conversions added; an event already written is not written (User Story 1 scenarios 2 to 6, FR-006).
- [x] T009 `chat_bridge/collect/cli.py`: `data/truth` by default, `--until`, no ingest, the progress lines and the closing ingest command (User Story 1 scenario 7, FR-007, FR-008).
- [x] T010 [P] Tests: SC-001 and SC-002 with saved pages and stand-in records; the command with stand-ins from the channels and from addresses.
- [x] T011 `README.md`, `README_tzh.md`, `docs/truth_format.md` section 7 (FR-007).
- [x] T012 Checks (ruff, ruff format, mypy, fast suite), `git ls-files --eol`; hand the work to the reviewer.
- [x] T013 (first version) Ask the maintainer for consent, then the smallest real run (SC-003) through `uv run chat-bridge collect <one article address> --into <a copy of data/truth>`; keep the terminal output and the seconds, set the file beside an earlier one section by section, record it in research.md and the README's time and cost.
- [x] T014 The file list and one commit message to the maintainer, saying what feature 013's collected pages and feature 015's ingest became.

## Second version: two steps (after the maintainer's first full run)

One fix commit the maintainer makes, after the checks.

- [x] T015 `chat_bridge/collect/store.py`: an event's folder named from its date and pages, `event.json` and the pages' text written whole, read back, the stored events from a date, removed only when it is a stored event of the collected folder (FR-010, User Story 3 scenario 4, SC-005).
- [x] T016 `chat_bridge/collect/cli.py`, `channels.py`: `collect` stores each event it finds or sorts, reads each page once, tells the search the stored events too, writes no truth file, ends with the `truth` command (User Stories 1 and 2).
- [x] T017 Move the making of files into `chat_bridge/truth/` (`maker.py`, `record.py`, `rules.py`, `truth_files.py`, `writing_prompt.md`); remove the second reader (`collect/checking.py`, `checking_prompt.md`) (FR-008).
- [x] T018 `chat_bridge/truth/cli.py`: `truth` with `--into`, `--limit`, `--workers`; the stored events, the closes read once, at most `--workers` events at once, the stored folder removed once the event is done, the events not written listed at the end, the ingest line when a file was written (User Story 3).
- [x] T019 [P] Tests: SC-001 to SC-005 with stand-ins (stored pages, stand-in runs that wait, a stop while two runs are under way).
- [x] T020 `README.md`, `README_tzh.md`, `docs/truth_format.md`: the three commands in order, where events are stored and that they are removed once made, the model runs and how many at once, the retries' cost (FR-007).
- [x] T021 Checks (ruff, ruff format, mypy, fast suite), `git ls-files --eol`; hand the work to the reviewer.
- [x] T022 Ask the maintainer for consent, then the smallest real run (SC-006) in a separate local data folder and into a copy of `data/truth`: `collect <three article addresses>`, then `truth --limit 3`; keep the terminal output and the seconds of each command; check `local_data/collected/` is empty; record it in research.md (2026-11-27; the README already says what the run showed).
- [x] T024 `chat_bridge/truth/record.py`: an item ending with its full stop inside a closing quotation mark is refused with that reason (research decision 23); tests.
- [x] T025 `chat_bridge/truth/writing_prompt.md`, `record.py`: `event_time` as the format's table of keys says, with each market's close given from `data/market_series.json` (decision 24); a test.
- [x] T026 research.md: a keyword group holding two things is left to the reviewer (decision 25).
- [x] T023 Checks (ruff, ruff format, mypy, fast suite), `git ls-files --eol`; the file list and one commit message to the maintainer.

## Fixes after the reviewer's check of the 2026-12-02 run

One fix commit each.

- [x] T027 `chat_bridge/collect/store.py`, `chat_bridge/truth/maker.py`, `chat_bridge/truth/cli.py`: a source's `accessed` is the day `collect` read its page, in the computer's time zone, not the day `truth` runs (research decision 26); tests.
- [x] T028 Checks (ruff, ruff format, mypy, fast suite), `git ls-files --eol`; hand the work to the reviewer.
- [x] T029 `chat_bridge/truth/record.py`: the full stop that ends an item inside its closing quotation mark is moved after the mark before the checks; a quotation in the middle and `..."` are left as written (research decision 27); tests.
- [x] T030 Checks (ruff, ruff format, mypy, fast suite), `git ls-files --eol`; hand the work to the reviewer.

## Fixes after the reviewer's check of the 2026-12-03 run

One fix commit, after the real run (SC-008).

- [x] T031 `docs/truth_format.md`: the table of length ceilings, measured from the 71 files, with their medians beside them, said to be ceilings, not targets (FR-011, research decision 29).
- [x] T032 `chat_bridge/truth/rules.py`: the ceilings read from that table; a format without it stops the command; tests.
- [x] T033 `chat_bridge/truth/record.py`: `no_material` in the schema, refused beside items; each ceiling counted, the front matter's too, one reason per ceiling passed; tests (SC-007) (FR-012, FR-014).
- [x] T034 `chat_bridge/truth/writing_prompt.md`, `record.py`, `truth_files.py`: what to write and each fact once (decision 30); three examples and the folder's publisher names (decision 31, FR-013); tests.
- [x] T035 `chat_bridge/truth/maker.py`, `cli.py`: an event with no material is not written, is named with its reason and page addresses, and its stored folder is removed (decision 32, FR-014); tests.
- [x] T036 `chat_bridge/collect/pages.py`, `store.py`, `chat_bridge/truth/record.py`: each page's author kept and shown in its source tag (FR-015, decision 33); tests.
- [x] T037 `README.md`, `README_tzh.md`: an event whose pages hold nothing on the targets is not written.
- [x] T038 Checks (ruff, ruff format, mypy, fast suite), `git ls-files --eol`; hand the work to the reviewer.
- [x] T039 Ask the maintainer for consent, then the smallest real run (SC-008); set each file beside the one written before and beside the 71; record it in research.md, Runs.
- [x] T040 The file list and one commit message to the maintainer.

## Key events only, three pages each, a page's date bounded by the window (2026-12-04)

One fix commit. The maintainer: a page's date is the report's own date (a live page keeps its
own); find three sources including Reuters and an authority, not every page; only the events
that had a real effect, not one a day.

- [x] T041 `chat_bridge/collect/channels_prompt.md`, `channels.py`, `grouping_prompt.md`, `grouping.py`, `cli.py`: only key events; at most `sources` pages an event (the format's table), official first, then a Reuters story, then the page that adds most; `collect` keeps no more (research decision 34).
- [x] T042 `chat_bridge/collect/pages.py`, `cli.py`: from the channels, a page's date is not taken from before the window's start (htmldate's `min_date`) (research decision 35).
- [x] T043 `docs/truth_format.md`, `chat_bridge/truth/rules.py`, `record.py`: the `sources` ceiling, 3, and a record citing more is refused; tests.
- [x] T044 The run: `collect --until 2026-12-01`, then `truth` into `data/truth` (research, Runs).
- [x] T045 The file lists and the two commit messages to the maintainer, after the reviewer's reading. (He did not commit: the 11-30 Taiwan day and the pages without `www.` were to be fixed first, and the files had no Reuters story.)
- [x] T046 `chat_bridge/collect/channels.py`: a page without `www.` is on its channel's site (research decision 36); a test.
- [x] T047 `chat_bridge/collect/channels_prompt.md`: a Reuters story is looked for on the channel that carries Reuters for every event and is not left out as a repeat (research decision 36).
- [x] T048 `chat_bridge/truth/maker.py`, `cli.py`, both READMEs: a record is asked for up to three times (research decision 36); tests.
- [x] T049 The run again from the channels, then `truth`; the two runs put together; the file lists and the two commit messages to the maintainer.
