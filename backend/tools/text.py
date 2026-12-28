"""Small text helpers shared by search and fact checking."""

import re
from itertools import pairwise

_WORD_NUMBERS = {
    w: str(i)
    for i, w in enumerate(
        ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
         "eleven", "twelve"]
    )
}  # fmt: skip
_SCALES = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12, "lakh": 1e5, "crore": 1e7}
_NUMBER = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(thousand|million|billion|trillion|lakh|crore)?\b", re.I)
STOP_WORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "did", "do", "does", "for",
    "from", "had", "has", "have", "how", "in", "into", "is", "it", "its", "of", "on", "or", "over",
    "than", "that", "the", "their", "there", "these", "they", "this", "to", "under", "up", "was",
    "were", "what", "when", "where", "which", "while", "who", "why", "will", "with", "would",
    "about", "after", "also", "between", "both", "can", "more", "most", "much", "many", "not", "no",
    "said", "says",
})  # fmt: skip


def squash(text: str) -> str:
    """Lower case, plain quotes and dashes, single spaces: for comparing quotes."""
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"}))
    return re.sub(r"\s+", " ", text).strip().lower()


def numbers(text: str) -> set[float]:
    """Every number in the text. "1.2 million" and "1,200,000" are the same number."""
    found = set()
    for word, digit in _WORD_NUMBERS.items():
        text = re.sub(rf"\b{word}\b", digit, text, flags=re.I)
    for match in _NUMBER.finditer(text):
        value = float(match[1].replace(",", ""))
        found.add(round(value * _SCALES.get((match[2] or "").lower(), 1), 6))
    return found


def content_words(text: str) -> set[str]:
    """Words that carry meaning, cut to a rough stem so that "plants" matches "plant"."""
    words = re.findall(r"[^\W\d_]{2,}", text.lower())
    return {re.sub(r"(?:ing|ed|es|s)$", "", w)[:7] for w in words if w not in STOP_WORDS}


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 2]


def windows(text: str) -> list[str]:
    """Single sentences and pairs of neighbours: a fact is often split over two."""
    parts = sentences(text)
    return parts + [f"{a} {b}" for a, b in pairwise(parts)]


def chunk(text: str, size: int = 900) -> list[str]:
    """Split into passages of whole sentences. The last sentence of a passage is repeated
    at the start of the next, so a fact that spans the border stays in one piece."""
    chunks: list[str] = []
    current: list[str] = []
    for sentence in sentences(text):
        sentence = sentence[: size * 2]
        if current and sum(map(len, current)) + len(sentence) > size:
            chunks.append(" ".join(current))
            current = current[-1:]
        current.append(sentence)
    return [*chunks, " ".join(current)] if current else chunks
