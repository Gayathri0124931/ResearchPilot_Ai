"""Search, document reading, text helpers and the word-overlap checker."""

import io
from itertools import pairwise

import docx
import httpx
import pytest
from pydantic import SecretStr

from backend.config import get_settings
from backend.services.library import Library
from backend.tools.document_reader import DocumentError, read_document
from backend.tools.text import chunk, numbers, sentences
from backend.tools.web_search import Document, SearchError, TavilySearch


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1.2 million people", {1_200_000}),
        ("1,200,000 people", {1_200_000}),
        ("₹5 crore and 3 lakh", {50_000_000, 300_000}),
        ("two of ten", {2, 10}),
        ("38% in 2024", {38, 2024}),
        ("model X200 and v1.2.3", set()),
    ],
)
def test_numbers(text, expected):
    assert numbers(text) == expected


def test_sentences_keep_decimals_together():
    assert sentences("It costs 3.4 million. Dr. No one knows why.")[0] == "It costs 3.4 million."


def test_chunks_overlap_by_one_sentence():
    text = " ".join(f"Sentence number {i} is here." for i in range(60))
    pieces = chunk(text, 300)
    assert len(pieces) > 3
    for one, two in pairwise(pieces):
        assert two.startswith(sentences(one)[-1])


def test_library_stores_a_page_once_and_checks_quotes(embedder):
    library = Library(embedder)
    page = Document("T", "The plant “cost” 410 million\n tarins. It opened late.", "P", "https://x.example")
    assert library.add(page) == library.add(page) == "S1"
    assert library.contains("S1", 'the plant "cost" 410 million tarins')
    assert not library.contains("S1", "The plant cost 400 million tarins")
    assert not library.contains("S2", "It opened late")
    assert library.search("plant cost", 3, exclude={"S1"}) == []
    library.close()


@pytest.mark.parametrize(
    ("claim", "text", "label"),
    [
        ("Voltari sold 76,000 scooters.", "Last year Voltari sold 76,000 scooters.", "supports"),
        ("Voltari sold 76,000 scooters.", "Last year Voltari sold 67,000 scooters.", "contradicts"),
        ("Voltari sold 76,000 scooters.", "Last year Ekrin sold 67,000 scooters.", "neutral"),
        ("Voltari sold 76,000 scooters in 2024.", "Voltari sold 50,000 scooters in 2023.", "neutral"),
        ("The mine is profitable.", "The mine is not profitable.", "contradicts"),
        # The words match only when two sentences are put together: not a conflict.
        ("Voltari made 5 new scooters.", "Voltari made cars. It has 9 new scooters.", "neutral"),
        ("The mine is profitable.", "The weather was fine all week.", "neutral"),
    ],
)
def test_word_overlap_checker(verifier, claim, text, label):
    assert verifier.judge([(claim, text)])[0].label == label


def tavily(monkeypatch, handler):
    monkeypatch.setattr(get_settings(), "tavily_api_key", SecretStr("tvly-test"))
    client = httpx.Client(base_url="https://api.tavily.com", transport=httpx.MockTransport(handler))
    return TavilySearch(client)


def test_tavily_results(monkeypatch):
    def handler(request):
        assert request.url.path == "/search"
        return httpx.Response(200, json={"results": [
            {"title": "Full", "url": "https://www.news.example/a", "content": "short", "raw_content": "long text"},
            {"title": "", "url": "https://b.example/x", "content": "snippet", "raw_content": None},
            {"title": "Script", "url": "javascript:alert(1)", "content": "bad"},
            {"title": "Empty", "url": "https://c.example", "content": " "},
        ]})  # fmt: skip

    found = tavily(monkeypatch, handler).search("q")
    assert [(d.publisher, d.text) for d in found] == [("news.example", "long text"), ("b.example", "snippet")]
    assert found[1].title == "b.example"


@pytest.mark.parametrize(("code", "words"), [(401, "key is not valid"), (432, "monthly limit"), (500, "error 500")])
def test_tavily_errors_are_explained(monkeypatch, code, words):
    with pytest.raises(SearchError, match=words):
        tavily(monkeypatch, lambda r: httpx.Response(code)).search("q")


def test_web_search_without_a_key():
    with pytest.raises(SearchError, match="TAVILY_API_KEY"):
        TavilySearch()


def test_word_files_are_read_with_their_tables():
    document = docx.Document()
    document.add_paragraph("A paragraph about scooters.")
    document.add_table(1, 2).rows[0].cells[1].text = "76,000"
    buffer = io.BytesIO()
    document.save(buffer)
    text = read_document("a.docx", buffer.getvalue())
    assert "about scooters" in text and "76,000" in text


@pytest.mark.parametrize(
    ("name", "data", "words"),
    [
        ("a.exe", b"x" * 50, "Only PDF"),
        ("a.pdf", b"not a pdf at all, sorry", "could not be read"),
        ("a.docx", b"not a zip at all, sorry", "could not be read"),
        ("a.txt", b"\xff\xfe\x00 broken text file", "UTF-8"),
        ("a.txt", b"  ", "No text"),
        ("a.txt", b"x" * (10 * 1024 * 1024 + 1), "10 MB"),
    ],
)
def test_unusable_files_are_explained(name, data, words):
    with pytest.raises(DocumentError, match=words):
        read_document(name, data)
