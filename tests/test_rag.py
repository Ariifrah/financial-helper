from app.config import Settings
from app.embeddings import HashingEmbedder
from app.qa import NO_CONTEXT, answer_question
from app.rag import VectorStore, chunk_text, load_chunks, load_sources
import pytest

S = Settings()


def make_store():
    return VectorStore(HashingEmbedder(), load_chunks(S.docs_dir, S.chunk_words, S.chunk_overlap))


def test_chunk_text_respects_size_and_overlaps():
    text = "\n\n".join(" ".join(f"w{p}_{i}" for i in range(60)) for p in range(10))
    chunks = chunk_text(text, chunk_words=150, overlap=20)
    assert len(chunks) > 1
    assert all(len(c.split()) <= 150 for c in chunks)
    # overlap: the start of each chunk repeats the end of the previous one
    assert chunks[1].split()[:20] == chunks[0].split()[-20:]


def test_chunk_text_handles_empty_and_long_paragraph():
    assert chunk_text("") == []
    assert all(len(c.split()) <= 100 for c in chunk_text(" ".join(["x"] * 1000), 100, 10))


def test_corpus_loads_with_sources():
    chunks = load_chunks(S.docs_dir, S.chunk_words, S.chunk_overlap)
    assert len(chunks) >= 20
    assert {c.source for c in chunks} == set(load_sources(S.docs_dir))


def test_related_question_returns_grounded_citations():
    out = answer_question("What is dollar cost averaging?", make_store(), None, S, load_sources(S.docs_dir))
    assert out["grounded"] and out["citations"]
    assert out["citations"][0]["url"].startswith("https://en.wikipedia.org/")
    assert "averaging" in out["citations"][0]["snippet"].lower()  # snippet is the relevant sentence, not the chunk start
    assert "averaging" in out["answer"].lower()


def test_unrelated_question_returns_no_citations():
    out = answer_question("What is the best recipe for chocolate cake?", make_store(), None, S, {})
    assert out["citations"] == [] and out["answer"] == NO_CONTEXT and not out["grounded"]


def test_llm_receives_context_and_question(fake_llm):
    out = answer_question("What is dollar cost averaging?", make_store(), fake_llm, S, {})
    assert out["mode"] == "llm" and out["answer"].startswith("Fake answer")
    system, user = fake_llm.calls[0]
    assert "[1]" in user and "dollar cost averaging" in user.lower()
    assert "Never recommend specific securities" in system


def test_faiss_and_numpy_retrieval_agree(monkeypatch):
    from app import rag

    indexed = make_store()
    assert indexed.index is not None
    monkeypatch.setattr(rag, "faiss", None)
    fallback = make_store()
    assert fallback.index is None
    question = "What is dollar cost averaging?"
    expected = indexed.search(question)
    actual = fallback.search(question)
    assert [c.id for c, _ in actual] == [c.id for c, _ in expected]
    assert [s for _, s in actual] == pytest.approx([s for _, s in expected], abs=1e-6)
