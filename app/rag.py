"""Retrieval for SecureServe: load the sample docs, store them, find context.

Flow:
    1. load_chunks() reads every .md file in app/data/docs and splits it into
       paragraph-sized chunks.
    2. embed() turns each chunk into a fixed-length vector.
    3. The chunks go into a store: ChromaDB when CHROMA_HOST is set (Compose
       and Kubernetes), otherwise a small in-memory store (tests, local runs).
    4. On /ask, search() embeds the question and returns the closest chunks.

Why our own embedding instead of a model: Chroma's default embedding needs
onnxruntime and downloads a model when the Pod starts. A hashed bag of words
needs neither, gives the same vector on every Pod, and is easy to explain.
It matches shared words, not meaning, which is enough for a few short docs.
"""

import hashlib
import logging
import math
import os
import re
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("secureserve.rag")
# The Chroma client logs every HTTP call at INFO, which floods the Pod logs.
logging.getLogger("httpx").setLevel(logging.WARNING)

DOCS_DIR = Path(__file__).parent / "data" / "docs"
COLLECTION = "secureserve-docs"
DIMENSIONS = 4096
MAX_CHUNK_CHARS = 800

# Common words carry no meaning for matching, so they are skipped.
STOPWORDS = set(
    "a an and are as at be by can do does for from how i if in is it my of on "
    "or the to what when where which who why will with you your".split()
)


@dataclass
class Chunk:
    id: str
    source: str
    text: str


@dataclass
class Hit:
    source: str
    text: str
    score: float


# ---------- Loading and embedding ----------


def load_chunks(docs_dir: Path = DOCS_DIR) -> list[Chunk]:
    """Split each doc on blank lines, joining short paragraphs up to MAX_CHUNK_CHARS."""
    chunks = []
    for path in sorted(docs_dir.glob("*.md")):
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", path.read_text("utf-8"))]
        current = ""
        for paragraph in filter(None, paragraphs):
            if current and len(current) + len(paragraph) > MAX_CHUNK_CHARS:
                chunks.append(Chunk(f"{path.name}#{len(chunks)}", path.name, current))
                current = ""
            current = f"{current}\n\n{paragraph}" if current else paragraph
        if current:
            chunks.append(Chunk(f"{path.name}#{len(chunks)}", path.name, current))
    return chunks


def tokens(text: str) -> list[str]:
    """Lowercase words without stopwords, with a plural "s" removed (books -> book)."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [
        w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
        for w in words
        if w not in STOPWORDS and len(w) > 1
    ]


def embed(text: str) -> list[float]:
    """Hash each word and word pair into one of DIMENSIONS slots, then scale to length 1.

    sha256 only spreads words over slots. Python's hash() would give
    different slots on each Pod, so it cannot be used.
    """
    words = tokens(text)
    # Word pairs too, so "late fee" scores higher where the words sit together.
    terms = words + [f"{a} {b}" for a, b in zip(words, words[1:], strict=False)]
    vector = [0.0] * DIMENSIONS
    for word in terms:
        slot = int.from_bytes(hashlib.sha256(word.encode()).digest()[:8], "big")
        vector[slot % DIMENSIONS] += 1.0
    length = math.sqrt(sum(v * v for v in vector))
    return [v / length for v in vector] if length else vector


# ---------- Stores ----------


class MemoryStore:
    """Keeps vectors in a list and compares by cosine similarity."""

    kind = "memory"

    def __init__(self):
        self.items: list[tuple[Chunk, list[float]]] = []

    def add(self, chunks: list[Chunk]) -> None:
        self.items = [(c, embed(c.text)) for c in chunks]

    def search(self, question: str, k: int) -> list[Hit]:
        query = embed(question)
        scored = [
            Hit(c.source, c.text, sum(a * b for a, b in zip(query, v, strict=True)))
            for c, v in self.items
        ]
        scored.sort(key=lambda h: h.score, reverse=True)
        return [h for h in scored[:k] if h.score > 0]


class ChromaStore:
    """Stores the same vectors in the ChromaDB server."""

    kind = "chroma"

    def __init__(self, host: str, port: int):
        import chromadb  # imported here so tests do not need a Chroma server

        # No usage data sent to Chroma's servers.
        settings = chromadb.Settings(anonymized_telemetry=False)
        self.client = chromadb.HttpClient(host=host, port=port, settings=settings)
        self.client.heartbeat()  # fail now, not on the first question
        # Cosine distance, so scores match MemoryStore. We pass our own
        # vectors, so Chroma never loads its default embedding model.
        self.collection = self.client.get_or_create_collection(
            COLLECTION, metadata={"hnsw:space": "cosine"}, embedding_function=None
        )

    def add(self, chunks: list[Chunk]) -> None:
        # upsert, not add: both API Pods ingest on start, and the same ids
        # just overwrite each other instead of making duplicates.
        self.collection.upsert(
            ids=[c.id for c in chunks],
            documents=[c.text for c in chunks],
            metadatas=[{"source": c.source} for c in chunks],
            embeddings=[embed(c.text) for c in chunks],
        )

    def search(self, question: str, k: int) -> list[Hit]:
        result = self.collection.query(
            query_embeddings=[embed(question)],
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )
        hits = [
            Hit(meta["source"], doc, 1.0 - distance)
            for doc, meta, distance in zip(
                result["documents"][0],
                result["metadatas"][0],
                result["distances"][0],
                strict=True,
            )
        ]
        return [h for h in hits if h.score > 0]


# ---------- Setup ----------


def build_store():
    """Connect to Chroma if CHROMA_HOST is set, else use memory. Then ingest."""
    chunks = load_chunks()
    host = os.getenv("CHROMA_HOST", "").strip()
    store = None
    if host:
        port = int(os.getenv("CHROMA_PORT", "8000"))
        try:
            store = ChromaStore(host, port)
        except Exception as exc:  # any connection problem: keep serving
            logger.warning(
                "Chroma at %s:%s unreachable (%s), using memory", host, port, exc
            )
    if store is None:
        store = MemoryStore()
    store.add(chunks)
    logger.info("RAG ready: %d chunks in %s store", len(chunks), store.kind)
    return store
