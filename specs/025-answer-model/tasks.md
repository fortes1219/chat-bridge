# Tasks: Pick the model that answers

The feature is one commit.

- [x] T001 Service: the two lists, the `model` request field, the arguments per program, the record (FR-001 to FR-005), with fast tests.
- [x] T002 Page: the picker, the address, the request (FR-006), with tests.
- [x] T003 Checks: ruff, ruff format, mypy, the fast suite; the page's lint, format, type check and tests; line endings. The page is not built in the project: a running service serves the built page.
- [x] T005 A page left open while the service is updated (FR-007, FR-008): the login states keep their shape, the models at `GET /chat/models`; `GET /page/build`, the page's HTML not cached, the out-of-date notice; with tests.
- [x] T006 In headless Edge with stand-in programs (SC-003, SC-004): the last commit's page against this service; this page across a restart serving another build.
- [x] T004 One real run per program (SC-002), the maintainer's approval first with the count of model calls. The maintainer asked both from the page; the records are in research, "Real runs".
