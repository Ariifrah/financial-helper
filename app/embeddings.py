"""Embedders: a dependency-free hashed TF-IDF one (default offline / tests) and OpenAI's API."""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from typing import Protocol

import httpx
import numpy as np

STOPWORDS = frozenset(
    "a an the and or but if of to in on at by for with from as is are was were be been being it its this that "
    "these those i you he she we they them his her our your their what which who whom how why when where do does "
    "did done can could should would will may might must not no yes than then so such into over under about "
    "also more most other some any each both few many much very just".split()
)
_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if len(t) > 1 and t not in STOPWORDS]


class Embedder(Protocol):
    name: str
    default_min_score: float

    def fit(self, texts: list[str]) -> None: ...
    def embed(self, texts: list[str]) -> np.ndarray: ...


def _normalize(arr: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (arr / norms).astype(np.float32)


class HashingEmbedder:
    """Hashed bag-of-words with IDF weights learned from the corpus. No network, deterministic."""

    name = "hashing"
    default_min_score = 0.12

    def __init__(self, dim: int = 2048):
        self.dim = dim
        self.idf = np.ones(dim, dtype=np.float32)

    def _bucket(self, token: str) -> int:
        return int.from_bytes(hashlib.blake2b(token.encode(), digest_size=8).digest(), "big") % self.dim

    def fit(self, texts: list[str]) -> None:
        df = np.zeros(self.dim, dtype=np.float32)
        for t in texts:
            for b in {self._bucket(tok) for tok in tokenize(t)}:
                df[b] += 1
        n = max(len(texts), 1)
        self.idf = (np.log((1 + n) / (1 + df)) + 1.0).astype(np.float32)

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, t in enumerate(texts):
            for tok, c in Counter(tokenize(t)).items():
                b = self._bucket(tok)
                out[i, b] += (1 + math.log(c)) * self.idf[b]
        return _normalize(out)


class OpenAIEmbedder:
    name = "openai"
    default_min_score = 0.30

    def __init__(self, api_key: str, base_url: str, model: str, timeout: float = 30.0):
        self.api_key, self.base_url, self.model, self.timeout = api_key, base_url, model, timeout

    def fit(self, texts: list[str]) -> None:  # nothing to learn
        return None

    def embed(self, texts: list[str]) -> np.ndarray:
        vecs: list[list[float]] = []
        for i in range(0, len(texts), 64):
            r = httpx.post(
                f"{self.base_url}/embeddings",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "input": texts[i : i + 64]},
                timeout=self.timeout,
            )
            r.raise_for_status()
            data = sorted(r.json()["data"], key=lambda d: d["index"])
            vecs.extend(d["embedding"] for d in data)
        return _normalize(np.array(vecs, dtype=np.float32))
