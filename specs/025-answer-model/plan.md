# Plan: Pick the model that answers

The work follows `contract.json` in this folder: one item, one commit.

## Service

- `chat_bridge/chat/programs.py`: `ModelChoice` (id, name); the protocol's `models()`;
  `reply_in_shape`, `stream_answer` take `model`.
- `chat_bridge/chat/claude_code.py`: the alias list; `--model <id>` on every run, `opus` when
  none is chosen. Each program module names its own `DEFAULT_MODEL`.
- `chat_bridge/chat/codex.py`: the catalog read with `codex debug models`, kept per process;
  `-m <id>` when a model is chosen.
- `chat_bridge/chat/schemas.py`: `ProgramState.models`; `ChatRequest.model`.
- `chat_bridge/chat/service.py`, `router.py`, `split.py`, `chat_bridge/strategy/revision.py`: the
  model passed with the effort to every run of a question; checked against the program's list;
  kept in the record.

## Page

- `frontend/src/service/schema/program.ts`, `schema/chat.ts`, `api/`: the models and the request
  field.
- `frontend/src/views/chat/components/ModelPicker.vue` (new), `ChatPanel.vue`, `ChatPage.vue`,
  `composables/useAddressState.ts`, `composables/useAsk.ts`, `i18n`.

## A page left open while chat-bridge is updated

- `chat_bridge/chat/schemas.py`, `service.py`, `router.py`: the login states keep their shape;
  `GET /chat/models`.
- `chat_bridge/web.py`: `GET /page/build`; the page's HTML with `Cache-Control: no-cache`.
- `frontend/src/service/` (`schema/page.ts`, `contract/page.ts`, `api/page.ts`),
  `frontend/src/queries/` (`use-models-query.ts`, `use-page-build-query.ts`),
  `frontend/src/views/chat/composables/usePageOutdated.ts`, `ChatPage.vue`, `i18n`.

## Tests

`tests/chat/`, `tests/strategy/`, `tests/web/`, `frontend/tests/`.
