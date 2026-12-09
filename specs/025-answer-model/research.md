# Research: Pick the model that answers

## Packages

| Need | Package | Version | License | Size | Dependency declared in | Called in |
|---|---|---|---|---|---|---|
| A model picker in the question box's footer (decision 3) | @nuxt/ui | 4.13.0 | MIT | none added: already a dependency | `nuxt-ui-templates/chat-vue@ce4ef47:package.json:22` | `nuxt-ui-templates/chat-vue@ce4ef47:src/components/chat/Prompt.vue:66-70`; `src/components/ModelSelect.vue:8-20` |
| The model in the page's request and program schemas, checked when read | zod | 4.6.7 | MIT | none added: already a dependency | `middleapi/orpc@26175d2:playgrounds/contract-first/package.json:23` | `middleapi/orpc@26175d2:playgrounds/contract-first/src/contract/sse.ts:2`, `:11` |
| The model in the service's request model, refused when not offered | pydantic | 2.14.3 | MIT | none added: already a dependency | `fastapi/full-stack-fastapi-template@77e550a:backend/pyproject.toml:10` | `Azure-Samples/rag-postgres-openai-python@ecaafc4:src/backend/fastapi_app/api_models.py:5`, `:93-97` |

No package is added.

## Advisories

No package or version changes.

## Decisions

### 1. Claude Code's list is its documented aliases

Claude Code 2.1.328's `--help`: "--model <model> Model for the current session. Use an alias for
the latest model (e.g. 'fable', 'opus', or 'sonnet') or a model's full name". Its model
configuration page (code.claude.com/docs/en/model-config.md, "Model aliases", read 2026-12-06)
lists `default` ("reverts to the runtime default for your account"), `opus`, `sonnet`, `haiku` and
`fable`, with `best`, `opusplan` and the `[1m]` variants. `default` is left out (below). `best`
is the same model as `opus`;
`opusplan` only differs in plan mode, which the chat does not use; the `[1m]` variants bill to
credits on some plans. They are left out.

The same page: "No Fable model is the account-type default on any plan or provider. Select one
explicitly", and Fable "can bill to usage credits instead of drawing on your plan's included
limits". A chat answered by Fable without the page asking for it came from the user's own setting
(`model` in their settings file). The page lists the `--model` flag before the settings file in
its order of priority ("Setting your model"), so starting every run with `--model` keeps that
setting out.

The first build started a run with no model chosen as `--model default`. On the maintainer's
account, whose own setting is Fable, that run still ran Fable 5.1 and failed: "Fable 5.1 requires
usage credits" (chat record 69, 2026-12-06; the same question with `--model opus`, record 68,
answered). Why `default` resolved to Fable is not known: the page's words do not say it reads the
settings file. So `default` is not offered, and a run with no model chosen names `opus`, the
runtime default the same page gives for Pro, Max, Ultra, Team and Enterprise accounts. On a plan
without Opus that choice fails and the user picks another; no such plan was run.

### 2. Codex's list is its own catalog

Codex 0.171.0 has `codex debug models`, "Render the raw model catalog as JSON", and `codex exec -m,
--model <MODEL>`. Each catalog entry has `slug`, `display_name`, `priority` and `visibility`
(`list` or `hide`). The list offered is the `list` entries, by `priority`. Reading the catalog
calls no model. It is read with the login status and kept for the process; a model the catalog
does not list is refused. The chat starts Codex with `--ignore-user-config`, so without `-m` it
runs the catalog's default, not the user's own `model` setting.

### 3. The picker is the effort picker's twin

The page's effort picker (feature 018) is a `USelect` in the question box's footer, as the Nuxt UI
chat template's model select (`ModelSelect.vue:8-20`); the model picker is a second one beside it.
The model is kept in the address as the effort is. Until the models are read, or when they cannot
be, the picker is left out and a question names no model.

### 4. A page left open while chat-bridge is updated

The first build added the models to `GET /chat/programs`. Every page schema is strict, so a page
opened before the update refused the login states with one field more, and its login gate
showed "the chat service cannot be reached" until the person reloaded. The login states keep
their shape now and the models have their own address, `GET /chat/models`.

For later updates the page learns that it is older than the service. Precedents, each read at
its source:

- Mattermost keeps the build hash it loaded with and, when the server's differs, shows "A new
  version of Mattermost is available." with "Refresh the app now"; it reloads only on that click
  (`mattermost/mattermost@5cbbb76b:webapp/channels/src/components/announcement_bar/version_bar/version_bar.tsx:15-16`,
  `:22-34`, `:42-50`).
- Open WebUI reads the server's version each time its socket connects again and compares it
  with the one the page has (`open-webui/open-webui@b6db862a:src/routes/+layout.svelte:221-233`);
  it reloads at once, which this page does not do: a reload clears the conversation.
- Vite's build guide (`vitejs/vite` main, `docs/guide/build.md:87`, read 2026-12-09): "make sure
  to set `Cache-Control: no-cache` on the HTML file, otherwise the old assets will be still
  referenced."

So the service serves `GET /page/build` with the stamp of the sources its build was made from,
and the page's HTML with `Cache-Control: no-cache`. The page keeps the first build it reads,
reads it again when its Socket.IO connection comes back after a drop, and shows Mattermost's
kind of notice when they differ. A build without a stamp names none, and the page then says
nothing.

Runs (2026-12-09, headless Edge, stand-in programs, a scratch database, port 8011):

- SC-003: the page built from the last commit, against this service: the chat opened, a question
  was answered, on `opus`, with no page error.
- SC-004: this page served as build A; the service restarted serving build B on the same port.
  The notice showed 1.9 seconds after the restart, the chat stayed usable, Reload opened the page
  without the notice, and a question was answered on `opus`.

### Real runs (SC-002)

The maintainer asked from the page on 2026-12-09, with the effort at Default; the chat records
show:

- Record 70, Claude Code, no model chosen: the split and the answer were both started with
  `--model opus`; 1,992 characters, no error. Before this feature the same setup failed on
  Fable (records 65 to 67, no `--model`; record 69, `--model default`).
- Record 71, Codex, GPT-6.2-Sol chosen: the split and the answer were both started with
  `-m gpt-6.2-sol` after `exec`; 622 characters, no error.
