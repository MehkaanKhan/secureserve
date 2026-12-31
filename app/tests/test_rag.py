"""RAG tests: loading, embedding and search. They use the memory store."""

import pytest

from app import rag


def test_every_doc_is_loaded_and_chunked():
    chunks = rag.load_chunks()
    sources = {c.source for c in chunks}
    assert sources == {
        "academic-calendar.md",
        "exam-rules.md",
        "it-services.md",
        "library.md",
    }
    assert all(len(c.text) <= rag.MAX_CHUNK_CHARS for c in chunks if "\n\n" in c.text)
    assert len({c.id for c in chunks}) == len(chunks)  # ids are unique


def test_chunks_respect_the_size_limit(tmp_path):
    paragraph = "word " * 100  # 500 characters
    (tmp_path / "long.md").write_text("\n\n".join([paragraph] * 4))
    chunks = rag.load_chunks(tmp_path)
    assert len(chunks) == 4  # two paragraphs would pass 800 characters


def test_embedding_has_unit_length_and_is_repeatable():
    vector = rag.embed("Library opening hours")
    assert len(vector) == rag.DIMENSIONS
    assert sum(v * v for v in vector) == pytest.approx(1.0)
    assert vector == rag.embed("library OPENING hours!")


def test_embedding_of_only_stopwords_is_zero():
    assert not any(rag.embed("what is the"))


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What time does the library close on Saturday?", "library.md"),
        ("Can I bring my phone into the exam hall?", "exam-rules.md"),
        ("How do I connect to campus Wi-Fi?", "it-services.md"),
        ("When is the spring semester mid-semester break?", "academic-calendar.md"),
    ],
)
def test_search_finds_the_right_doc(question, expected):
    store = rag.MemoryStore()
    store.add(rag.load_chunks())
    hits = store.search(question, k=3)
    assert hits[0].source == expected
    assert hits == sorted(hits, key=lambda h: h.score, reverse=True)


def test_build_store_falls_back_to_memory_when_chroma_is_down(monkeypatch):
    monkeypatch.setenv("CHROMA_HOST", "127.0.0.1")
    monkeypatch.setenv("CHROMA_PORT", "1")  # nothing listens here

    class Broken:
        def __init__(self, host, port):
            raise ConnectionError("refused")

    monkeypatch.setattr(rag, "ChromaStore", Broken)
    store = rag.build_store()
    assert store.kind == "memory"
    assert store.search("library", k=1)
