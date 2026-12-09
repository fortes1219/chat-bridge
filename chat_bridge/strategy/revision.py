"""A question that asks to revise the strategy: the answer and a revised strategy, in one shape.

The program gets the sources and, as data, the profile, its targets, its rules and the latest
prices the service has, each with the time it is from. It answers and
proposes in one run, so the proposal's reasons come from the run that wrote the answer; the
answer then arrives whole. The proposal is checked against the profile and the answer's sources
and kept only when it passes.
"""

import asyncio
import functools
import json
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from chat_bridge.chat.programs import (
    AnsweringProgram,
    Effort,
    Program,
    ProgramError,
    UsageCallback,
)
from chat_bridge.chat.sources import Source
from chat_bridge.strategy import store
from chat_bridge.strategy.compute import RATE_SYMBOL, price_time, valuation
from chat_bridge.strategy.prices import PriceBook
from chat_bridge.strategy.proposal import (
    PROPOSAL_SCHEMA,
    CheckedProposal,
    ProposalReply,
    RevisionReply,
    check_proposal,
    first_problem,
    read_reply,
)
from chat_bridge.strategy.schemas import (
    HoldingValue,
    ProposalEvent,
    ProposalRefusal,
)
from chat_bridge.strategy.state import STATE

PROMPT_FILE = Path(__file__).with_name("revision_prompt.md")
# The answer's own limit, as for an answer that streams.
ANSWER_TIMEOUT_SECONDS = 600


class RevisionReplyError(ProgramError):
    """The program's reply is not an answer and a proposal in the asked-for shape."""


@functools.cache
def _prompt_template() -> str:
    return PROMPT_FILE.read_text(encoding="utf-8")


def system_prompt(today: date) -> str:
    return _prompt_template().replace("{{CURRENT_DATE}}", today.isoformat())


def _latest_price(symbol: str, book: PriceBook) -> dict[str, Any] | None:
    """A price and when it is from, as the program reads it; none when there is none."""
    quote = book.get(symbol)
    if quote is None:
        return None
    return {
        "price": str(quote.price),
        "previous_close": None
        if quote.previous_close is None
        else str(quote.previous_close),
        **price_time(quote).model_dump(mode="json"),
    }


# What the service computed for each holding, as the program reads it.
COMPUTED_FIELDS = ("value_TWD", "weight_percent", "profit_TWD", "profit_percent")


def _text(amount: Decimal | None) -> str | None:
    return None if amount is None else format(amount, "f")


def _computed(held: HoldingValue | None) -> dict[str, str | None]:
    """A holding's value, weight and profit as the service computed them, in Taiwan dollars; all
    none for a holding left out."""
    amounts = (
        (None, None, None, None)
        if held is None
        else (held.value, held.weight, held.profit, held.profit_percent)
    )
    return dict(zip(COMPUTED_FIELDS, map(_text, amounts), strict=True))


def strategy_input(profile: store.Profile, book: PriceBook) -> str:
    """The profile, its prices and what the service computed from them, as data between their own
    tags, so they read as data, not as part of the rules. The program is given the values, weights
    and profit, so it computes none of them."""
    rates = {
        currency: _latest_price(symbol, book)
        for currency, symbol in RATE_SYMBOL.items()
        if symbol is not None
    }
    valued = valuation(profile.holdings, book)
    value_of = {held.symbol: held for held in valued.holdings}
    data = {
        "holdings": [
            {
                "symbol": holding.symbol,
                "names": holding.names,
                "market": holding.market,
                "currency": holding.currency,
                # In plain notation: the database may hand 20000 back as 2E+4.
                "quantity": _text(holding.quantity),
                "average_cost": _text(holding.average_cost),
                "target_percent": profile.targets[holding.symbol],
                "latest_price": _latest_price(holding.symbol, book),
                **_computed(value_of.get(holding.symbol)),
            }
            for holding in profile.holdings
        ],
        # One unit of each currency in Taiwan dollars.
        "exchange_rates_to_TWD": rates,
        "total_value_TWD": _text(valued.total_value),
        "profit_TWD": _text(valued.profit),
        "profit_percent": _text(valued.profit_percent),
        # Holdings without a price or a rate, left out of the values, weights and totals.
        "left_out": valued.left_out,
        "targets_total_percent": sum(profile.targets.values()),
        "rules": [rule.model_dump() for rule in profile.rules],
    }
    return (
        f"<strategy>\n{json.dumps(data, ensure_ascii=False, indent=2)}\n</strategy>\n"
    )


async def revision_reply(
    program: AnsweringProgram,
    prompt: str,
    input_text: str,
    *,
    on_start: Callable[[list[str]], None],
    effort: Effort | None = None,
    model: str | None = None,
    on_usage: UsageCallback | None = None,
) -> RevisionReply:
    """Run the program once, at the question's level and on its model, for the answer and the
    proposal. Raises ProgramError when the run fails, takes too long, or its reply is not that
    shape."""
    try:
        reply: dict[str, Any] = await asyncio.wait_for(
            program.reply_in_shape(
                prompt,
                input_text,
                PROPOSAL_SCHEMA,
                on_start=on_start,
                effort=effort,
                model=model,
                on_usage=on_usage,
            ),
            ANSWER_TIMEOUT_SECONDS,
        )
    except TimeoutError:
        raise ProgramError(
            f"the answer did not finish within {ANSWER_TIMEOUT_SECONDS} seconds"
        ) from None
    try:
        return read_reply(reply)
    except ValidationError as error:
        raise RevisionReplyError(
            f"the reply is not an answer and a proposal: {first_problem(error)}"
        ) from None


async def proposal_event(
    proposal: ProposalReply | ProposalRefusal | None,
    profile: store.Profile,
    sources: list[Source],
    *,
    question: str,
    program: Program,
) -> ProposalEvent:
    """The checked proposal, kept as the open one; or why it was refused; or nothing, when the
    program proposed nothing or proposed the targets as they are."""
    if proposal is None:
        return ProposalEvent()
    if isinstance(proposal, ProposalRefusal):
        return ProposalEvent(refused=proposal)
    checked: CheckedProposal | ProposalRefusal = check_proposal(
        proposal, profile.symbols, {source.number for source in sources}
    )
    if isinstance(checked, ProposalRefusal):
        return ProposalEvent(refused=checked)
    # A program that sees no ground for a change may hand back the current targets instead of
    # null. That leaves nothing for the person to decide, so it is not kept and an open proposal
    # stays open.
    if checked.targets == profile.targets:
        return ProposalEvent()
    cited = {number for reason in checked.reasons for number in reason.sources}
    view = await store.save_proposal(
        question,
        program,
        checked,
        [source for source in sources if source.number in cited],
    )
    # The open proposal changed, so the strategy in memory is read again on next use.
    STATE.written()
    return ProposalEvent(proposal=view)
