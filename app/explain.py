"""Plain-English explanation of simulator output. The LLM only sees numbers computed by simulator.py."""
from __future__ import annotations

import json

from .llm import LLMClient, LLMError

SYSTEM = (
    "You explain investment-simulation results to beginners. Use ONLY the numbers given in the JSON. "
    "Do not invent or recompute figures. Do not recommend buying or selling anything. "
    "Write 4-6 short sentences: what the median outcome means, how wide the range is and why "
    "(volatility), what inflation does to the real value, and one reminder that this is an assumption-based "
    "illustration, not a prediction."
)


def _usd(x: float) -> str:
    return f"${x:,.0f}"


def template_explanation(r: dict) -> str:
    f, nom, real = r["inputs"], r["final"]["nominal"], r["final"]["real"]
    return (
        f"Over {f['years']} years you would put in {_usd(r['contributed'])}. In a typical outcome (the median "
        f"of {f['n_paths']:,} simulated paths) that grows to about {_usd(nom['p50'])}, or roughly "
        f"{_usd(real['p50'])} in today's dollars after {f['inflation']:.1%} yearly inflation. "
        f"In a weak market (10th percentile) it ends near {_usd(nom['p10'])}; in a strong one (90th percentile) "
        f"near {_usd(nom['p90'])}. About {r['prob_below_contributions']:.0%} of simulated paths finished below "
        f"what you contributed. The wider the gap between those numbers, the more volatile the mix. "
        f"These are assumption-based illustrations, not predictions."
    )


def explain(result: dict, llm: LLMClient | None) -> tuple[str, str]:
    """Returns (text, source) where source is 'llm' or 'template'."""
    if llm is not None:
        summary = {k: result[k] for k in ("inputs", "contributed", "portfolio", "final",
                                          "prob_below_contributions", "prob_below_contributions_real")}
        try:
            return llm.chat(SYSTEM, json.dumps(summary), max_tokens=350), "llm"
        except LLMError:
            pass
    return template_explanation(result), "template"
