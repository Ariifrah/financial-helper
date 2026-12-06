"""Ingest -> chunk -> embed -> FAISS index -> retrieve."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .embeddings import Embedder

try:
    import faiss  # type: ignore
except ImportError:  # pragma: no cover - numpy fallback keeps the app usable
    faiss = None


@dataclass(frozen=True)
class Chunk:
    id: int
    source: str  # file name, e.g. "investment.txt"
    text: str


def _units(text: str, max_words: int) -> list[list[str]]:
    """Paragraphs as word lists; paragraphs longer than max_words are split into windows."""
    units: list[list[str]] = []
    for para in re.split(r"\n\s*\n", text):
        words = para.split()
        for i in range(0, len(words), max_words):
            piece = words[i : i + max_words]
            if piece:
                units.append(piece)
    return units


def chunk_text(text: str, chunk_words: int = 220, overlap: int = 40) -> list[str]:
    """Pack whole paragraphs into ~chunk_words chunks; each chunk starts with the previous chunk's tail."""
    chunks: list[list[str]] = []
    cur: list[str] = []
    fresh = 0  # words in `cur` that are new (not carried-over overlap)
    # units are capped so that (overlap tail + unit) always fits inside one chunk
    for unit in _units(text, max(1, chunk_words - overlap)):
        if fresh and len(cur) + len(unit) > chunk_words:
            chunks.append(cur)
            cur = cur[-overlap:] if overlap else []
            fresh = 0
        cur = cur + unit
        fresh += len(unit)
    if cur and fresh:
        chunks.append(cur)
    return [" ".join(c) for c in chunks]


def load_sources(docs_dir: Path) -> dict[str, dict]:
    f = docs_dir / "sources.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def load_chunks(docs_dir: Path, chunk_words: int, overlap: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(Path(docs_dir).glob("*.txt")):  # sorted -> reproducible ids
        for text in chunk_text(path.read_text(encoding="utf-8"), chunk_words, overlap):
            chunks.append(Chunk(id=len(chunks), source=path.name, text=text))
    return chunks


class VectorStore:
    def __init__(self, embedder: Embedder, chunks: list[Chunk]):
        if not chunks:
            raise ValueError("No documents found to index")
        self.embedder, self.chunks = embedder, chunks
        texts = [c.text for c in chunks]
        embedder.fit(texts)
        self.vectors = embedder.embed(texts)
        if faiss is not None:
            self.index = faiss.IndexFlatIP(self.vectors.shape[1])  # cosine: vectors are L2-normalised
            self.index.add(self.vectors)
        else:
            self.index = None

    def search(self, query: str, k: int = 4) -> list[tuple[Chunk, float]]:
        q = self.embedder.embed([query])
        k = min(k, len(self.chunks))
        if self.index is not None:
            scores, ids = self.index.search(q, k)
            pairs = zip(ids[0], scores[0])
        else:
            sims = (self.vectors @ q[0])
            top = np.argsort(-sims)[:k]
            pairs = ((i, sims[i]) for i in top)
        return [(self.chunks[int(i)], float(s)) for i, s in pairs if i >= 0]
