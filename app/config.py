"""Runtime settings, read from environment variables (never hard-code secrets)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_token_param: str = "max_tokens"  # newer OpenAI models want "max_completion_tokens"
    embed_model: str = "text-embedding-3-small"
    use_local_embeddings: bool = False  # force the dependency-free hashing embedder
    docs_dir: Path = ROOT / "data" / "docs"
    chunk_words: int = 220
    chunk_overlap: int = 40
    top_k: int = 4
    min_score: float | None = None  # None -> use the embedder's default threshold
    rate_limit_per_min: int = 20
    cache_size: int = 256

    @classmethod
    def from_env(cls) -> "Settings":
        e = os.environ.get
        return cls(
            llm_api_key=e("LLM_API_KEY", ""),
            llm_base_url=e("LLM_BASE_URL", cls.llm_base_url).rstrip("/"),
            llm_model=e("LLM_MODEL", cls.llm_model),
            llm_token_param=e("LLM_TOKEN_PARAM", cls.llm_token_param),
            embed_model=e("EMBED_MODEL", cls.embed_model),
            use_local_embeddings=e("USE_LOCAL_EMBEDDINGS", "").lower() in {"1", "true", "yes"},
            docs_dir=Path(e("DOCS_DIR", str(cls.docs_dir))),
            chunk_words=int(e("CHUNK_WORDS", cls.chunk_words)),
            chunk_overlap=int(e("CHUNK_OVERLAP", cls.chunk_overlap)),
            top_k=int(e("TOP_K", cls.top_k)),
            rate_limit_per_min=int(e("RATE_LIMIT_PER_MIN", cls.rate_limit_per_min)),
        )
