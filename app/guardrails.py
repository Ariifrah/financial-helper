"""Cheap pre-LLM guardrail: refuse requests for personalised buy/sell calls. The system prompt is the second layer."""
from __future__ import annotations

import re
from dataclasses import dataclass

_ASSETS = r"(stock|stocks|share|shares|crypto|cryptos|coin|coins|bitcoin|etf|etfs|fund|funds|company|companies)"
ADVICE_PATTERNS = [
    re.compile(p, re.I)
    for p in [
        r"\b(should|can|could|shall) i (buy|sell|short|dump)\b",
        rf"\bwhat {_ASSETS} (should|do you recommend|to buy|to pick|to invest)\b",
        rf"\bwhich {_ASSETS}\b.*\b(buy|invest|pick|choose|best)\b",
        r"\b(is it|is now) a good time to (buy|sell|invest)\b",
        r"\btell me (what|which) .{0,40}(to buy|to sell)\b",
        r"\bgive me (a )?(stock|crypto) (pick|tip)s?\b",
    ]
]

REFUSAL = (
    "I can't tell you what to buy or sell. I'm an educational tool, not a financial advisor, and I don't know "
    "your full situation. I can explain how to evaluate an investment (fees, diversification, time horizon, "
    "risk), or you can try the Simulate tab to see how different asset mixes behave over time."
)


@dataclass(frozen=True)
class GuardResult:
    blocked: bool
    message: str | None = None


def check_question(question: str) -> GuardResult:
    for pat in ADVICE_PATTERNS:
        if pat.search(question):
            return GuardResult(True, REFUSAL)
    return GuardResult(False)
