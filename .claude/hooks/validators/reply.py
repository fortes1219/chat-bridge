"""The Stop hook: a reply to the Owner opens with the current item and is written in Chinese.

A failing reply is stopped once and the session rewrites it; when Claude Code is already continuing
because of this hook (stop_hook_active), the reply goes through and the failure is logged, so a turn
cannot loop. Any error here lets the reply through: this hook must never lock the Owner out."""

from __future__ import annotations

import json
import re
import sys

from utils.contract import TAG, ContractError, current
from utils.decision import log
from utils.roles import ROLES_PATH, Caller

FENCED = re.compile(r"```.*?```", re.DOTALL)
INLINE = re.compile(r"`[^`\n]*`")
# A Markdown link: its target is never prose, and a link whose text has no Han character names a
# file or a page, as a code span does.
LINK = re.compile(r"\[([^\]\n]*)\]\([^)\n]*\)")
URL = re.compile(r"https?://\S+")
# The CJK ideograph blocks, written by code point so this file stays ASCII.
HAN = re.compile(
    "["
    + chr(0x3400) + "-" + chr(0x4DBF)
    + chr(0x4E00) + "-" + chr(0x9FFF)
    + chr(0xF900) + "-" + chr(0xFAFF)
    + "]"
)  # fmt: skip
LATIN = re.compile(r"[A-Za-z]")
# A sentence ends at a Chinese full stop, question or exclamation mark, a Latin one, or a line break.
# A Latin full stop ends it only before a space or the end, so "0.2.0" stays one word.
SENTENCE_END = re.compile(
    "[" + chr(0x3002) + chr(0xFF01) + chr(0xFF1F) + r"!?\n]|\.(?=\s|$)"
)


def link_text(match: re.Match[str]) -> str:
    return match.group(1) if HAN.search(match.group(1)) else " "


def problems(text: str, item: str | None) -> list[str]:
    found: list[str] = []
    prose = INLINE.sub(" ", FENCED.sub(" ", text))
    prose = URL.sub(" ", LINK.sub(link_text, prose))
    lines = [line for line in prose.strip().splitlines() if line.strip()]
    first = lines[0] if lines else ""
    if item is not None and item not in TAG.findall(first):
        found.append(f"the first line does not name the current item [item: {item}]")
    untagged = TAG.sub(" ", prose)
    if len(HAN.findall(untagged)) < len(LATIN.findall(untagged)):
        found.append("outside code, there are fewer Han characters than Latin letters")
    opening = TAG.sub("", prose.strip()).strip()
    first_sentence = SENTENCE_END.split(opening, maxsplit=1)[0]
    if not HAN.search(first_sentence):
        found.append("the first sentence has no Han character")
    return found


def check(caller: Caller, call: dict[str, object]) -> None:
    text = str(call.get("last_assistant_message") or "")
    if not ROLES_PATH.exists() or not text.strip():
        return
    try:
        now = current()
    except ContractError:
        now = None
    found = problems(text, now.item.id if now is not None else None)
    if not found:
        return
    reason = "Rewrite the reply to the Owner: " + "; ".join(found) + "."
    if call.get("stop_hook_active"):
        log(caller, "Stop", f"LET THROUGH after one rewrite: {reason}")
        return
    log(caller, "Stop", f"STOPPED: {reason}")
    json.dump({"decision": "block", "reason": reason}, sys.stdout)
