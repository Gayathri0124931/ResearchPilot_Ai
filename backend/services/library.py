"""The sources of one research run: a numbered list, and their passages in ChromaDB."""

import threading
import uuid
from functools import lru_cache

import chromadb
from chromadb.config import Settings as ChromaSettings

from backend.config import get_settings
from backend.schemas import Passage, Source
from backend.services.embeddings import Embedder
from backend.tools.text import chunk, squash
from backend.tools.web_search import Document


@lru_cache
def _client() -> chromadb.ClientAPI:
    # In memory: the collection is only needed while the run is going on.
    return chromadb.EphemeralClient(ChromaSettings(anonymized_telemetry=False))


class Library:
    """Researchers work at the same time, so every change happens under a lock."""

    def __init__(self, embedder: Embedder):
        self.embedder = embedder
        self.sources: dict[str, Source] = {}
        self._texts: dict[str, str] = {}
        self._pieces: dict[str, list[str]] = {}
        self._known: dict[str, str] = {}
        self._lock = threading.Lock()
        self._name = f"run-{uuid.uuid4().hex}"
        self._collection = _client().create_collection(
            self._name, embedding_function=None, configuration={"hnsw": {"space": "cosine"}}
        )

    def add(self, document: Document, kind: str = "web") -> str:
        """Store a document once and return its source ID, such as S3."""
        text = document.text[: get_settings().max_source_chars]
        key = document.url or squash(text)[:500]
        with self._lock:
            if key in self._known:
                return self._known[key]
            source_id = f"S{len(self.sources) + 1}"
            self._known[key] = source_id
            self.sources[source_id] = Source(
                id=source_id,
                title=document.title[:200],
                publisher=document.publisher[:100],
                url=document.url,
                kind=kind,
            )
            self._texts[source_id] = squash(text)
            pieces = self._pieces[source_id] = chunk(text)
            if pieces:
                self._collection.add(
                    ids=[f"{source_id}-{i}" for i in range(len(pieces))],
                    embeddings=self.embedder.encode(pieces),
                    documents=pieces,
                    metadatas=[{"source": source_id}] * len(pieces),
                )
            return source_id

    def search(self, query: str, k: int, *, exclude: set[str] | None = None) -> list[Passage]:
        with self._lock:
            size = self._collection.count()
            if size == 0:
                return []
            result = self._collection.query(
                query_embeddings=self.embedder.encode([query]),
                n_results=min(k, size),
                where={"source": {"$nin": sorted(exclude)}} if exclude else None,
            )
        return [
            Passage(source_id=meta["source"], text=text, score=round(1 - distance, 3))
            for text, meta, distance in zip(
                result["documents"][0], result["metadatas"][0], result["distances"][0], strict=True
            )
        ]

    def contains(self, source_id: str, quote: str) -> bool:
        """Is the quote really in the source, word for word?"""
        return squash(quote).strip(" .\"'") in self._texts.get(source_id, "")

    def context(self, source_id: str, quote: str) -> str:
        """The passage around a quote. "It rose by 5%" means little without it."""
        wanted = squash(quote).strip(" .\"'")
        return next((p for p in self._pieces.get(source_id, []) if wanted in squash(p)), quote)

    def close(self) -> None:
        _client().delete_collection(self._name)
