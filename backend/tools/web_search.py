"""Where sources come from: the live web (Tavily) or a fixed collection of documents."""

import re
from pathlib import Path
from typing import NamedTuple, Protocol
from urllib.parse import urlsplit

import httpx

from backend.config import get_settings
from backend.services.embeddings import Embedder

_TAVILY_ERRORS = {401: "the key is not valid", 429: "too many requests", 432: "the monthly limit is used up"}


class SearchError(Exception):
    """The search service could not answer."""


class Document(NamedTuple):
    title: str
    text: str
    publisher: str
    url: str | None


class SearchProvider(Protocol):
    name: str
    credits_per_search: int

    def search(self, query: str) -> list[Document]: ...


class TavilySearch:
    """Tavily returns the text of each page, so the app never downloads pages itself.
    That also means a search result cannot make the server call an internal address."""

    name = "tavily"
    credits_per_search = 1  # search_depth "basic"

    def __init__(self, client: httpx.Client | None = None):
        settings = get_settings()
        if settings.tavily_api_key is None:
            raise SearchError("Web search needs a Tavily key. Set TAVILY_API_KEY, or use your own documents.")
        self.client = client or httpx.Client(
            base_url=settings.tavily_base_url,
            headers={"Authorization": f"Bearer {settings.tavily_api_key.get_secret_value()}"},
            timeout=30,
        )

    def search(self, query: str) -> list[Document]:
        body = {
            "query": query[:400],
            "search_depth": "basic",
            "max_results": get_settings().results_per_search,
            "include_raw_content": "text",
            "include_answer": False,
        }
        try:
            response = self.client.post("/search", json=body)
            response.raise_for_status()
            results = response.json()["results"]
        except httpx.HTTPStatusError as error:
            code = error.response.status_code
            reason = {
                401: "the key is not valid",
                429: "too many requests",
                432: "the monthly limit is used up",
            }
            raise SearchError(f"Tavily refused the search: {reason.get(code, f'error {code}')}") from error
        except (httpx.HTTPError, KeyError, ValueError) as error:
            raise SearchError(f"Tavily could not be reached ({type(error).__name__})") from error
        documents = []
        for item in results:
            url = str(item.get("url", ""))
            text = item.get("raw_content") or item.get("content") or ""
            # Only ordinary web links may appear as links in a report.
            if urlsplit(url).scheme in ("http", "https") and text.strip():
                host = urlsplit(url).hostname or ""
                documents.append(Document(item.get("title") or host, text, host.removeprefix("www."), url))
        return documents


class CorpusSearch:
    """Searches a folder of Markdown files as if it were the web. The benchmark uses it, so
    that every run sees the same sources and the right answers are known."""

    name = "corpus"
    credits_per_search = 0

    def __init__(self, folder: Path, embedder: Embedder):
        self.embedder = embedder
        self.documents: dict[str, Document] = {}
        for path in sorted(folder.glob("*.md")):
            header, body = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text("utf-8"), re.S).groups()
            meta = dict(line.split(": ", 1) for line in header.splitlines())
            self.documents[path.stem] = Document(
                meta["title"], body.strip(), meta["publisher"], f"https://example.org/{path.stem}"
            )
        self.order = list(self.documents.values())
        self.vectors = embedder.encode([f"{d.title}. {d.text}" for d in self.order])

    def search(self, query: str) -> list[Document]:
        scores = self.vectors @ self.embedder.encode([query])[0]
        return [self.order[i] for i in scores.argsort()[::-1][: get_settings().results_per_search]]


class NoSearch:
    """Research in the uploaded documents only."""

    name = "documents"
    credits_per_search = 0

    def search(self, query: str) -> list[Document]:
        return []
