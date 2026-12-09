"""The model a question is answered on: each program's list, the arguments it starts with, every
run of the question on it, and a model the program does not offer refused (spec 025), without
starting a model."""

import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from chat_bridge.chat import claude_code, codex, service
from chat_bridge.chat.programs import (
    Login,
    LoginStatus,
    ModelChoice,
    UnknownModelError,
)
from chat_bridge.chat.schemas import Source
from chat_bridge.chat.server import create_app
from chat_bridge.chat.split import SplitOutcome

SECTION = service.FoundSection(
    section_id=7,
    source=Source(
        number=1, file="data/truth/a.md", title="T", heading="H", event_date=None
    ),
    text="section text",
    score=0.03,
)
# The shape `codex debug models` prints: an object whose `models` holds the entries.
CATALOG = {
    "models": [
        {"slug": "b-model", "display_name": "B", "visibility": "list", "priority": 2},
        {"slug": "hidden", "display_name": "H", "visibility": "hide", "priority": 1},
        {"slug": "a-model", "display_name": "A", "visibility": "list", "priority": 1},
        {"slug": 7, "display_name": "no slug", "visibility": "list", "priority": 3},
    ]
}


def _command_lines(
    monkeypatch: pytest.MonkeyPatch, module: Any, model: str | None
) -> tuple[list[str], list[str]]:
    """The command lines of a shaped reply and of an answer on `model`; neither program starts."""

    async def not_started(args: list[str], *, with_input: bool) -> Any:
        raise OSError("not started")

    monkeypatch.setattr(module, "_start", not_started)
    monkeypatch.setattr(module, "find_executable", lambda: "program")
    shaped: list[str] = []
    streamed: list[str] = []

    async def run() -> None:
        with pytest.raises(OSError):
            await module.reply_in_shape(
                "rules", "input", {}, on_start=shaped.extend, model=model
            )
        with pytest.raises(OSError):
            async for _ in module.stream_answer(
                "rules", "input", on_start=streamed.extend, model=model
            ):
                pass

    asyncio.run(run())
    return shaped, streamed


@pytest.mark.parametrize("model", [claude_code.DEFAULT_MODEL, "sonnet", "fable"])
def test_claude_code_starts_on_the_model_the_question_names(
    monkeypatch: pytest.MonkeyPatch, model: str
) -> None:
    for args in _command_lines(monkeypatch, claude_code, model):
        at = args.index("--model")
        assert args[at + 1] == model
        assert args.count("--model") == 1


def test_codex_starts_on_a_chosen_model_after_exec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for args in _command_lines(monkeypatch, codex, "a-model"):
        at = args.index("-m")
        assert args[at + 1] == "a-model"
        assert at > args.index("exec")


@pytest.mark.parametrize("module", [claude_code, codex], ids=["claude-code", "codex"])
def test_a_run_without_a_model_names_none(
    monkeypatch: pytest.MonkeyPatch, module: Any
) -> None:
    # As `collect` and `truth` run.
    for args in _command_lines(monkeypatch, module, None):
        assert "--model" not in args
        assert "-m" not in args


def test_codexs_default_adds_no_model(monkeypatch: pytest.MonkeyPatch) -> None:
    for args in _command_lines(monkeypatch, codex, codex.DEFAULT_MODEL):
        assert "-m" not in args


def test_claude_codes_list_is_opus_then_its_other_aliases() -> None:
    offered = asyncio.run(claude_code.models())

    # Not `default`: on an account set to Fable it ran Fable, which bills to credits.
    assert [choice.id for choice in offered] == ["opus", "sonnet", "haiku", "fable"]
    assert offered[0].id == claude_code.DEFAULT_MODEL


def test_codexs_list_is_the_default_then_its_pickers_models_in_order() -> None:
    assert codex.listed_models(CATALOG) == [
        codex.DEFAULT_CHOICE,
        ModelChoice("a-model", "A"),
        ModelChoice("b-model", "B"),
    ]


def test_a_catalog_of_another_shape_lists_the_default_only() -> None:
    assert codex.listed_models(CATALOG["models"]) == [codex.DEFAULT_CHOICE]


def test_a_catalog_that_cannot_be_read_leaves_the_default_alone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def cannot_start(args: list[str], *, with_input: bool) -> Any:
        raise OSError("not started")

    monkeypatch.setattr(codex, "_catalog", [])
    monkeypatch.setattr(codex, "_start", cannot_start)
    monkeypatch.setattr(codex, "find_executable", lambda: "codex")

    assert asyncio.run(codex.models()) == [codex.DEFAULT_CHOICE]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """The service, with a search that finds one section and records that it ran."""
    searched: list[str] = []

    async def found(question: str) -> list[service.FoundSection]:
        searched.append(question)
        return [SECTION]

    monkeypatch.setattr(service, "find_sections", found)
    with TestClient(create_app(), base_url="http://127.0.0.1") as test_client:
        test_client.searched = searched  # type: ignore[attr-defined]
        yield test_client


@pytest.mark.parametrize("model", ["", "-m", "a b", "x" * 65, "opus;rm"])
def test_a_model_id_out_of_shape_is_refused_before_the_search(
    client: TestClient, model: str
) -> None:
    response = client.post("/chat/stream", json={"question": "q", "model": model})

    assert response.status_code == 422
    assert client.searched == []  # type: ignore[attr-defined]


def _question_runs(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Claude Code logged in; the split and the answer say which model they were given."""
    seen: dict[str, Any] = {"records": []}

    async def logged_in() -> LoginStatus:
        return LoginStatus(Login.LOGGED_IN, "claude.ai")

    async def split(
        program: object,
        question: str,
        holdings: object = None,
        *,
        series: object = None,
        effort: object = None,
        model: object = None,
    ) -> SplitOutcome:
        seen["split"] = model
        return SplitOutcome()

    async def answer(
        system_prompt: str,
        input_text: str,
        *,
        on_start: Any,
        effort: object = None,
        model: object = None,
        on_usage: object = None,
    ) -> AsyncIterator[str]:
        seen["answer"] = model
        yield "ok"

    async def record(question: str, answer: str, sections: Any, **kwargs: Any) -> None:
        seen["records"].append(kwargs)

    monkeypatch.setattr(claude_code, "login_status", logged_in)
    monkeypatch.setattr(claude_code, "stream_answer", answer)
    monkeypatch.setattr(service, "split_question", split)
    monkeypatch.setattr(service, "_record", record)
    return seen


@pytest.mark.parametrize(
    ("requested", "used"), [("sonnet", "sonnet"), (None, claude_code.DEFAULT_MODEL)]
)
def test_every_run_of_a_question_is_on_its_model(
    monkeypatch: pytest.MonkeyPatch, requested: str | None, used: str
) -> None:
    seen = _question_runs(monkeypatch)

    async def run() -> None:
        async for _ in service.answer_stream("q", [SECTION], requested_model=requested):
            pass

    asyncio.run(run())

    assert seen["split"] == used
    assert seen["answer"] == used
    [kept] = seen["records"]
    assert kept["model"] == used


def test_a_model_the_program_does_not_offer_is_refused_before_it_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = _question_runs(monkeypatch)

    async def run() -> None:
        async for _ in service.answer_stream(
            "q", [SECTION], requested_model="gpt-6.2-sol"
        ):
            pass

    with pytest.raises(UnknownModelError, match="gpt-6.2-sol"):
        asyncio.run(run())

    assert "split" not in seen
    assert "answer" not in seen
    [kept] = seen["records"]
    assert "gpt-6.2-sol" in kept["error"]


def test_the_programs_list_their_models(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def logged_in() -> LoginStatus:
        return LoginStatus(Login.LOGGED_IN, "account")

    async def codex_models() -> list[ModelChoice]:
        return codex.listed_models(CATALOG)

    monkeypatch.setattr(claude_code, "login_status", logged_in)
    monkeypatch.setattr(codex, "login_status", logged_in)
    monkeypatch.setattr(codex, "models", codex_models)

    listed = client.get("/chat/models").json()

    assert [entry["program"] for entry in listed] == ["claude-code", "codex"]
    assert listed[0]["models"][0] == {"id": "opus", "name": "Opus"}
    assert [model["id"] for model in listed[1]["models"]] == [
        "default",
        "a-model",
        "b-model",
    ]


def test_the_login_states_keep_the_shape_a_page_opened_earlier_reads(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A page opened before the models existed checks each state strictly: a field more and it
    # refuses the list, and says the service cannot be reached.
    async def logged_in() -> LoginStatus:
        return LoginStatus(Login.LOGGED_IN, "account")

    monkeypatch.setattr(claude_code, "login_status", logged_in)
    monkeypatch.setattr(codex, "login_status", logged_in)

    states = client.get("/chat/programs").json()

    assert states == [
        {"program": "claude-code", "state": "logged in"},
        {"program": "codex", "state": "logged in"},
    ]


def test_a_question_from_a_page_that_sends_no_model_runs_on_claude_codes_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The request a page opened before the picker sends: the question, the program, the level.
    seen = _question_runs(monkeypatch)

    async def run() -> None:
        async for _ in service.answer_stream("q", [SECTION], None, None):
            pass

    asyncio.run(run())

    assert seen["answer"] == "opus"
