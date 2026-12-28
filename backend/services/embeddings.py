"""Sentence vectors for search."""

import logging
from functools import lru_cache
from typing import Protocol

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

from backend.config import get_settings
from backend.tools.text import STOP_WORDS

log = logging.getLogger(__name__)


class Embedder(Protocol):
    name: str
    relevant: float  # cosine similarity from which a sentence is about the question

    def encode(self, texts: list[str]) -> np.ndarray:
        """One row per text, each of length 1."""
        ...


class NeuralEmbedder:
    relevant = 0.45

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer  # slow import, only when used

        self.name = model_name
        self.model = SentenceTransformer(model_name, device="cpu")

    def encode(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


class HashingEmbedder:
    """Matches pieces of words, not meaning. For tests, and where models cannot be downloaded."""

    name = "hashing"
    relevant = 0.22

    def __init__(self):
        self.vectorizer = HashingVectorizer(
            n_features=2048,
            analyzer="char_wb",
            ngram_range=(3, 5),
            alternate_sign=False,
            preprocessor=lambda t: " ".join(w for w in t.lower().split() if w not in STOP_WORDS),
        )

    def encode(self, texts: list[str]) -> np.ndarray:
        return self.vectorizer.transform(texts).toarray().astype("float32")


@lru_cache
def get_embedder() -> Embedder:
    settings = get_settings()
    if settings.models == "simple":
        return HashingEmbedder()
    try:
        return NeuralEmbedder(settings.embedding_model)
    except (ImportError, OSError) as error:
        if settings.models == "neural":
            raise
        log.warning("Sentence Transformers is not available (%s). Using word matching.", error)
        return HashingEmbedder()
