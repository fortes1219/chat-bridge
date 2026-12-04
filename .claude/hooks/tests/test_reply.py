"""The Stop hook: a reply to the Owner opens with the current item and is written in Chinese; a
failing reply is stopped once; the prompt-side hooks put the current item in front of the session and
never block, even when something is broken."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import CHECK, FEATURE, Project, build

ITEM = {
    "id": "3",
    "title": "search",
    "files": ["chat_bridge/search/"],
    "checks": [CHECK],
}
CHINESE = (
    "[item: 3] \u7b2c 3 \u9805\u505a\u5b8c\u4e86\uff0c\u6e2c\u8a66\u5168\u904e\u3002"
)


@pytest.fixture()
def work(tmp_path: Path, scratch: Path) -> Project:
    project = build(tmp_path / "work", scratch, roles=True)
    project.open_contract([ITEM], "3")
    return project


def stopped(project: Project, text: str, active: bool = False) -> bool:
    out = project.event(
        "writer", "Stop", last_assistant_message=text, stop_hook_active=active
    )
    return bool(out) and json.loads(out).get("decision") == "block"


@pytest.mark.parametrize(
    ("is_stopped", "text"),
    [
        (False, CHINESE),
        (
            False,
            "[item: 3] 0.2.0 \u7248\u7684\u641c\u5c0b\u6539\u597d\u4e86\uff0c\u6e2c\u8a66\u5168\u904e\u3002",
        ),
        (
            False,
            "[item: 3] \u6539\u597d\u4e86\uff1a`chat_bridge/search/service.py` \u63db\u6210 `bm25s`\uff0c\u8dd1 `uv run --no-sync pytest` \u5168\u904e\u3002",
        ),
        (
            False,
            "[item: 3] \u4e0b\u9762\u662f\u9019\u4e00\u6b21\u8981\u4ea4\u7684 commit \u6e05\u55ae\uff0c\u5167\u5bb9\u90fd\u5c0d\u904e\u4e86\uff1a\n```\nfix: search ranks by bm25\n```\n\u8acb\u4f60\u770b\u904e\u518d\u6536\u3002",
        ),
        (
            True,
            "[item: 3] Done. All tests pass and the search now ranks by BM25, see the files. \u597d",
        ),
        (
            False,
            "[item: 3] \u6539\u4e86\u4e94\u500b\u6a94\uff1a[service.py](chat_bridge/search/service.py)\u3001"
            "[tokenizer.py](chat_bridge/tokenizer.py)\u3001[contract.py](.claude/hooks/utils/contract.py)\u3001"
            "[spec.md](specs/023-work-contract/spec.md)\u3001[README.md](https://example.com/x/README.md)\uff0c"
            "\u90fd\u8dd1\u904e\u6e2c\u8a66\u3002",
        ),
        (True, "\u7b2c 3 \u9805\u505a\u5b8c\u4e86\uff0c\u6e2c\u8a66\u5168\u904e\u3002"),
        (True, "[item: 4] \u7b2c 4 \u9805\u505a\u5b8c\u4e86\u3002"),
        (
            True,
            "[item: 3] All done.\n\u5f8c\u9762\u662f\u4e2d\u6587\uff0c\u4f46\u7b2c\u4e00\u53e5\u662f\u82f1\u6587\uff0c\u6574\u5247\u4e5f\u662f\u82f1\u6587\u6bd4\u8f03\u591a\u4e00\u4e9b words words words.",
        ),
    ],
)
def test_reply_checks(work: Project, is_stopped: bool, text: str) -> None:
    assert stopped(work, text) is is_stopped


def test_a_rewrite_that_still_fails_goes_through(work: Project) -> None:
    assert stopped(work, "English only.", active=True) is False
    assert "LET THROUGH" in work.log()[-1]


def test_without_a_contract_only_the_language_is_checked(work: Project) -> None:
    work.close_contract()
    assert stopped(work, "\u7b2c 3 \u9805\u505a\u5b8c\u4e86\u3002") is False
    assert stopped(work, "English only.") is True


def test_each_prompt_gets_the_current_item(work: Project) -> None:
    out = json.loads(work.event("writer", "UserPromptSubmit", prompt="\u7e7c\u7e8c"))
    context = out["hookSpecificOutput"]["additionalContext"]
    assert "[item: 3]" in context and "chat_bridge/search/" in context


def test_after_compaction_the_item_is_back(work: Project) -> None:
    out = json.loads(work.event("writer", "SessionStart", source="compact"))
    assert "[item: 3]" in out["hookSpecificOutput"]["additionalContext"]


def test_the_compaction_summary_is_told_to_keep_the_item(work: Project) -> None:
    out = work.event("writer", "PreCompact", trigger="manual")
    assert "[item: 3]" in out and "Keep in the summary" in out


@pytest.mark.parametrize("broken", ["state", "contract", "roles"])
def test_something_broken_never_blocks(work: Project, broken: str) -> None:
    if broken == "state":
        (work.root / ".claude" / "docs" / "contract_state.json").write_text(
            "{x", encoding="utf-8"
        )
    elif broken == "contract":
        (work.root / FEATURE / "contract.json").write_text("[]", encoding="utf-8")
    else:
        (work.root / ".claude" / "hooks" / "roles.json").write_text(
            "{x", encoding="utf-8"
        )
    # Each call exits 0 (check=True in event), and none of them blocks.
    prompt = work.event("writer", "UserPromptSubmit", prompt="\u7e7c\u7e8c")
    assert '"decision"' not in prompt
    work.event("writer", "PreCompact", trigger="manual")
    work.event("writer", "SessionStart", source="compact")
    assert stopped(work, "\u7b2c 3 \u9805\u505a\u5b8c\u4e86\u3002") is False


def test_an_unknown_event_does_nothing(work: Project) -> None:
    assert work.event("writer", "Notification", message="x") == ""
