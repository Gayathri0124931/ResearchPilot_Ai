"""Tests use the word-matching models, the baseline and a temporary database."""

import os
import tempfile

os.environ.update(
    MODELS="simple",
    LLM_PROVIDER="baseline",
    DATABASE_URL=os.environ.get("TEST_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db"),
    GEMINI_API_KEY="",
    TAVILY_API_KEY="",
)

import pytest

from backend.config import ROOT
from backend.services.embeddings import get_embedder
from backend.services.verifier import get_verifier
from backend.tools.web_search import CorpusSearch


@pytest.fixture(scope="session")
def embedder():
    return get_embedder()


@pytest.fixture(scope="session")
def verifier():
    return get_verifier()


@pytest.fixture(scope="session")
def corpus(embedder):
    return CorpusSearch(ROOT / "datasets" / "corpus", embedder)
