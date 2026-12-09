# Feature: Pick the model that answers

## Why

The chat starts Claude Code without naming a model, so Claude Code takes the model the user set
for their own Claude Code. A user whose own setting is Fable gets an error on every question when
their plan bills Fable to usage credits ("Fable 5.1 requires usage credits"). The page offers the
program and the effort, not the model.

## What changes

Next to the effort picker in the question box, a model picker lists the models of the chosen
program. The chosen model is in the page's address, is sent with the question, and is used for
every run of the question: the split, the answer and the strategy revision.

- Claude Code: the aliases its documentation lists for `--model`: `opus`, `sonnet`, `haiku`,
  `fable`. A chat question always starts it with `--model`, `opus` when none is chosen, so the
  user's own setting no longer picks the model. The documented `default` alias is not offered: on
  the maintainer's account, set to Fable, a run with `--model default` still ran Fable and failed
  for want of usage credits.
- Codex: its default (no `-m`) and the models its own catalog lists as shown in its picker
  (`codex debug models`, entries whose visibility is `list`), in the catalog's order.

## User stories

### US1: The user picks the model

1. The picker shows the chosen program's models; the default is selected first.
2. A chosen model answers the question; the record of the question keeps it.
3. A reload keeps the model; choosing another program selects that program's default when the
   model is not one of its own.

### US2: A model the program does not offer is refused

1. A model id out of shape is refused with a 422 before the search. A model the chosen program
   does not offer is refused before the program runs: the stream ends with an `error` event that
   names the model, and the question is recorded.

### US3: A page left open while chat-bridge is updated

1. A page opened before the update still answers. A page opened before this feature checks every
   reply strictly, so the login states keep their shape and the models come from their own
   address.
2. Once the restarted service is reached again, the page says it is out of date and offers to
   reload; the person chooses when.

## Requirements

- FR-001: `GET /chat/models` gives, for each program, the models it offers, its default first:
  an id and a name. Codex's catalog is read once per process; one that cannot be read leaves the
  default only, and is read again next time. `GET /chat/programs` keeps its shape: a page opened
  before this feature checks it strictly and would refuse one more field.
- FR-002: `POST /chat/stream` takes `model`. Without it, the program's default is used. A model
  outside the program's list is refused as US2 says; the catalog is read only when a model other
  than the default is named.
- FR-003: A chat question's Claude Code runs get `--model <id>`, `opus` when none is chosen.
  Codex runs get `-m <id>`; its default adds nothing. `collect` and `truth` name no model, as
  before.
- FR-004: The split, the answer and the revision of a question all run on its model.
- FR-005: The question's record keeps the model.
- FR-006: The page keeps the model in its address as `model`; an id the chosen program does not
  offer falls back to its default. Models that cannot be read leave the picker out, and a question
  names no model.
- FR-007: A page opened before the service was updated keeps answering questions, on the
  program's default model.
- FR-008: The service says which build of the page it serves (`GET /page/build`) and sends the
  page with `Cache-Control: no-cache`. The page keeps the build it read first, reads it again
  each time its connection to the service comes back after a drop, and when the two differ shows
  that it is out of date, with a Reload button. It never reloads by itself: the conversation on
  the page would be lost.

## Success criteria

- SC-001: Fast tests: the lists; the arguments each program is started with, per model; a model
  outside the list refused; the picker, the address and the request on the page.
- SC-002: One real run per program, the maintainer's approval first with the count of model
  calls: Claude Code with no model chosen, Codex with a listed model; each answers, and the record
  shows the model.
- SC-003: In a real browser, a page built before this feature stays open while the service is
  updated: it still reads the login states and sends a question without an error.
- SC-004: In a real browser, a page of this feature stays open while the service restarts serving
  another build: the notice shows, the chat stays usable, Reload opens the new page, and a
  question is answered.

## Not done

- Models outside the two lists, typed by hand.
- Telling, before a question is asked, which models the user's plan bills to credits. Claude
  Code's own picker shows it; its command line does not.
- The README line, which waits for the search work's commit: both change the same README files.
- A model for `collect` and `truth`. Their Claude Code runs still take the user's own setting.
