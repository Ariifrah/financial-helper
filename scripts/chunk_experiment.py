"""Compare chunk sizes on a small hand-written question set (hit@k = expected phrase appears in top-k chunks).

Usage: python scripts/chunk_experiment.py          # offline hashing embedder
       LLM_API_KEY=... python scripts/chunk_experiment.py   # uses OpenAI embeddings instead
Put the resulting table on your slides: it justifies the chunk size you picked (chunking is graded).
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import Settings  # noqa: E402
from app.main import build_store  # noqa: E402
from app.rag import load_chunks  # noqa: E402

# (question, phrase that must appear in a correct chunk)
EVAL = [
    ("What is dollar cost averaging?", "dollar cost averaging"),
    ("How long should an emergency fund last?", "emergency fund"),
    ("What is a P/E ratio?", "price to earnings"),
    ("What does diversification do for risk?", "diversification"),
    ("What is the difference between value and growth investing?", "growth investing"),
    ("What is a dividend aristocrat?", "dividend aristocrat"),
    ("How is a credit score ranged?", "300-850"),
    ("What is momentum investing?", "momentum"),
    ("What are alternative investments?", "alternative investments"),
    ("What is micro-investing?", "micro-investing"),
]


def main() -> None:
    base = Settings.from_env()
    print(f"embedder: {'openai' if base.llm_api_key and not base.use_local_embeddings else 'hashing'}")
    print(f"{'chunk_words':>11} {'overlap':>7} {'chunks':>6} {'hit@1':>6} {'hit@4':>6}")
    for words, overlap in [(100, 20), (220, 40), (400, 60)]:
        s = Settings(**{**base.__dict__, "chunk_words": words, "chunk_overlap": overlap})
        store = build_store(s)
        h1 = h4 = 0
        for q, phrase in EVAL:
            hits = [c.text.lower() for c, _ in store.search(q, 4)]
            h1 += phrase in hits[0] if hits else 0
            h4 += any(phrase in t for t in hits)
        print(f"{words:>11} {overlap:>7} {len(store.chunks):>6} {h1/len(EVAL):>6.0%} {h4/len(EVAL):>6.0%}")


if __name__ == "__main__":
    os.environ.setdefault("USE_LOCAL_EMBEDDINGS", "")
    main()
