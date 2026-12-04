"""The work contract: the writer changes only the current item's files, messages name the item, the
state and the permit are out of the tools' reach, and a broken contract refuses edits but not talk."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import CHECK, FEATURE, Project, build

SEARCH = {
    "id": "3",
    "title": "search",
    "files": ["chat_bridge/search/"],
    "checks": [CHECK],
}
INGEST = {
    "id": "4",
    "title": "ingest",
    "files": ["chat_bridge/ingest/service.py"],
    "checks": [CHECK],
}


@pytest.fixture()
def work(tmp_path: Path, scratch: Path) -> Project:
    project = build(tmp_path / "work", scratch, roles=True)
    project.open_contract([SEARCH, INGEST], "3")
    return project


@pytest.mark.parametrize(
    ("answer", "tool", "target"),
    [
        ("deny", "Edit", "<project>/chat_bridge/ingest/service.py"),
        ("deny", "Write", "<project>/README.md"),
        ("deny", "Bash", "sed -i 's/a/b/' chat_bridge/ingest/service.py"),
        ("deny", "Bash", "echo x > chat_bridge/chat/service.py"),
        ("deny", "Edit", "<project>/chat_bridge/search/../ingest/service.py"),
        ("allow", "Edit", "<project>/chat_bridge/search/service.py"),
        ("allow", "Edit", "<project>/Chat_Bridge/Search/service.py"),
        ("allow", "Edit", "<project>\\chat_bridge\\search\\service.py"),
        ("allow", "Edit", "chat_bridge/search/service.py"),
        ("allow", "Edit", "<project>/specs/001-x/plan.md"),
        (None, "Write", "<project>/.claude/docs/extra/graph.md"),
        (None, "Bash", "echo x > chat_bridge/search/out.txt"),
    ],
)
def test_writer_edits_follow_the_item(
    work: Project, answer: str | None, tool: str, target: str
) -> None:
    assert work.ask("writer", tool, target) == answer


def test_refusal_names_the_item_and_its_files(work: Project) -> None:
    work.ask("writer", "Edit", "<project>/chat_bridge/ingest/service.py")
    assert "item 3" in work.log()[-1] and "chat_bridge/search/" in work.log()[-1]


def test_no_contract_refuses_project_edits_but_not_specs(work: Project) -> None:
    work.close_contract()
    assert (
        work.ask("writer", "Edit", "<project>/chat_bridge/search/service.py") == "deny"
    )
    assert work.ask("writer", "Write", "<project>/specs/001-x/contract.json") == "allow"


def test_a_changed_contract_refuses_edits_but_lets_messages_through(
    work: Project,
) -> None:
    contract = work.root / FEATURE / "contract.json"
    contract.write_text(contract.read_text(encoding="utf-8") + " ", encoding="utf-8")
    assert (
        work.ask("writer", "Edit", "<project>/chat_bridge/search/service.py") == "deny"
    )
    assert work.ask("writer", "SendMessage", "no tag, fixing the contract") == "allow"


@pytest.mark.parametrize(
    "item",
    [
        {**SEARCH, "owner": "x"},
        {**SEARCH, "files": ["../outside/"]},
        {**SEARCH, "files": ["chat_bridge\\search\\"]},
        {**SEARCH, "files": ["C:/abs/"]},
        {**SEARCH, "files": ["specs/"]},
        {**SEARCH, "checks": [{"run": "rm -rf /", "expect": {"exit": 0}}]},
        {
            **SEARCH,
            "checks": [{"run": "uv run --no-sync pytest", "expect": {"exit": 1}}],
        },
    ],
)
def test_a_contract_outside_the_allowed_shape_refuses_edits(
    work: Project, item: dict[str, object]
) -> None:
    work.open_contract([item], "3")
    assert (
        work.ask("writer", "Edit", "<project>/chat_bridge/search/service.py") == "deny"
    )


@pytest.mark.parametrize(
    ("answer", "session", "message"),
    [
        ("allow", "writer", "[item: 3] done"),
        ("allow", "reviewer", "[item: 3] passed"),
        ("deny", "writer", "done\n[item: 3]"),
        ("deny", "reviewer", "[item: 4] next"),
        ("deny", "writer", "no tag"),
    ],
)
def test_messages_name_the_current_item(
    work: Project, answer: str, session: str, message: str
) -> None:
    assert work.ask(session, "SendMessage", message) == answer


def test_the_reviewer_moves_the_item(work: Project) -> None:
    work.open_contract([SEARCH, INGEST], "4")
    assert work.ask("reviewer", "SendMessage", "[item: 4] next") == "allow"
    assert (
        work.ask("writer", "Edit", "<project>/chat_bridge/ingest/service.py") == "allow"
    )


@pytest.mark.parametrize(
    ("answer", "session", "tool", "target"),
    [
        ("deny", "writer", "Write", "<project>/.claude/docs/contract_state.json"),
        ("deny", "writer", "Bash", "cat x > .claude/docs/contract_state.json"),
        ("allow", "reviewer", "Write", "<project>/.claude/docs/contract_state.json"),
        ("deny", "writer", "Write", "<project>/.claude/docs/commit_permit.json"),
        ("deny", "reviewer", "Write", "<project>/.claude/docs/commit_permit.json"),
        ("deny", "reviewer", "Bash", "echo {} > .claude/docs/commit_permit.json"),
    ],
)
def test_state_and_permit_are_out_of_reach(
    work: Project, answer: str, session: str, tool: str, target: str
) -> None:
    assert work.ask(session, tool, target) == answer


def test_a_clone_gets_no_contract_checks(clone: Project) -> None:
    assert clone.ask("writer", "Edit", "<project>/chat_bridge/anything.py") == "allow"
    assert clone.ask("writer", "SendMessage", "no tag") == "allow"


def test_the_reviewer_runs_the_guard_tests(project: Project) -> None:
    assert (
        project.ask("reviewer", "Bash", "uv run --no-sync pytest .claude/hooks/tests")
        is None
    )
    assert (
        project.ask(
            "reviewer", "Bash", "uv run --no-sync pytest .claude/hooks/tests; rm x"
        )
        == "deny"
    )


def test_the_state_names_a_contract_under_specs(work: Project) -> None:
    state = work.root / ".claude" / "docs" / "contract_state.json"
    value = json.loads(state.read_text(encoding="utf-8"))
    state.write_text(
        json.dumps({**value, "contract": "chat_bridge/contract.json"}), encoding="utf-8"
    )
    assert (
        work.ask("writer", "Edit", "<project>/chat_bridge/search/service.py") == "deny"
    )
