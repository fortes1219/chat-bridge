"""The maintainer's "(commit)": a one-time permit for the writer to commit.

The UserPromptSubmit hook writes it when the prompt he typed says "(commit)". That hook also fires on
a message another session sends, a background task's report and a scheduled task, and its input does
not say who wrote the prompt, so a prompt carrying any of their markers gives no permit, and text he
pasted is taken out first. A permit lasts PERMIT_MINUTES or one commit.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta

from utils.places import DOCS_DIR

PERMIT_PATH = DOCS_DIR / "commit_permit.json"
PERMIT_MINUTES = 30
# "(commit)", with ASCII or full-width parentheses (U+FF08, U+FF09), as a phone keyboard may type.
WORD = re.compile(
    "[(" + chr(0xFF08) + r"]\s*commit\s*[)" + chr(0xFF09) + "]", re.IGNORECASE
)
PASTED = re.compile(
    r"<pasted_content id=\"([^\"]*)\">.*?</pasted_content id=\"\1\">", re.DOTALL
)
NOT_TYPED = re.compile(
    r"<(cross-session-message|task-notification|system-reminder)\b", re.IGNORECASE
)


def commit_request(prompt: str) -> tuple[bool, str | None]:
    """Whether the prompt gives a permit, and, when it says (commit) but gives none, the marker
    that kept it from counting, so the session can tell the Owner instead of failing silently."""
    if WORD.search(PASTED.sub("", prompt)) is None:
        return False, None
    marker = NOT_TYPED.search(prompt)
    if marker is not None:
        return False, f"<{marker.group(1)}>"
    return True, None


def grant(session: str, now: datetime | None = None) -> None:
    stamp = (now or datetime.now()).isoformat(timespec="seconds")
    PERMIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    PERMIT_PATH.write_text(
        json.dumps({"granted": stamp, "session": session, "used": False}),
        encoding="utf-8",
        newline="\n",
    )


def valid(now: datetime | None = None) -> bool:
    if not PERMIT_PATH.exists():
        return False
    try:
        permit = json.loads(PERMIT_PATH.read_text(encoding="utf-8"))
        granted = datetime.fromisoformat(str(permit["granted"]))
    except (OSError, ValueError, KeyError, TypeError):
        return False
    if permit.get("used") is not False:
        return False
    age = (now or datetime.now()) - granted
    return timedelta(0) <= age <= timedelta(minutes=PERMIT_MINUTES)


def use() -> None:
    permit = json.loads(PERMIT_PATH.read_text(encoding="utf-8"))
    permit["used"] = True
    PERMIT_PATH.write_text(json.dumps(permit), encoding="utf-8", newline="\n")
