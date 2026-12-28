"""Decides whether a text supports a claim, contradicts it, or says nothing about it.

The neural verifier uses a natural language inference (NLI) model that runs on the CPU.
It is independent of the language model that wrote the claim, so it does not share its
mistakes, and it costs nothing. Numbers are checked separately by code, because NLI
models are known to overlook a wrong figure.
"""

import logging
import re
from functools import lru_cache
from typing import Literal, NamedTuple, Protocol

from backend.config import get_settings
from backend.tools.text import STOP_WORDS, content_words, numbers, sentences, windows

log = logging.getLogger(__name__)
_NEGATION = re.compile(r"\b(?:not|no|never|none|without|neither|nor|cannot|denied|denies|\w+n't)\b", re.I)
_OPENERS = {"around", "nearly", "almost", "some", "every", "each", "one", "only", "all"}
CANDIDATES = 3  # windows of the text that are compared with the claim


class Judgement(NamedTuple):
    label: Literal["supports", "contradicts", "neutral"]
    score: float
    window: str


class Verifier(Protocol):
    name: str

    def judge(self, pairs: list[tuple[str, str]]) -> list[Judgement]:
        """Judge (claim, text) pairs."""
        ...


def _overlap(claim: str, text: str) -> float:
    wanted = content_words(claim)
    return len(wanted & content_words(text)) / len(wanted) if wanted else 0.0


def _is_single(window: str) -> bool:
    """A conflict must lie in one sentence. Two sentences share words with almost any claim
    on the same topic, and NLI models then see contradictions where there are none."""
    return len(sentences(window)) == 1


def _comparable(claim: str, window: str) -> bool:
    """Two statements can only contradict each other if they are about the same thing.
    Another company's sales, or another year's, are different facts and not a conflict."""
    names = {w.lower() for w in re.findall(r"\b[A-Z][\w-]+", claim)} - STOP_WORDS - _OPENERS
    if not names <= set(re.findall(r"[\w-]+", window.lower())):
        return False
    figures = numbers(claim)
    years = {n for n in figures if 1900 <= n <= 2100}
    if not years or years == figures:
        return True  # if the year is the only figure, it may be the very thing in dispute
    other_years = {n for n in numbers(window) if 1900 <= n <= 2100}
    return not other_years or bool(years & other_years)


def _best_windows(claim: str, text: str) -> list[str]:
    """The parts of the text that share the most words and numbers with the claim."""
    figures = numbers(claim)
    ranked = sorted(
        windows(text),
        key=lambda w: (_overlap(claim, w) + 0.3 * bool(figures & numbers(w)), -len(w)),
        reverse=True,
    )
    return ranked[:CANDIDATES]


class NeuralVerifier:
    supports_at = 0.6
    contradicts_at = 0.9

    def __init__(self, model_name: str):
        from sentence_transformers import CrossEncoder  # slow import, only when used

        self.name = model_name
        self.model = CrossEncoder(model_name, device="cpu", max_length=256)
        labels = {str(v).lower(): int(k) for k, v in self.model.config.id2label.items()}
        self.entailment, self.contradiction = labels["entailment"], labels["contradiction"]

    def judge(self, pairs: list[tuple[str, str]]) -> list[Judgement]:
        flat = [(i, w) for i, (claim, text) in enumerate(pairs) for w in _best_windows(claim, text)]
        if not flat:
            return [Judgement("neutral", 0.0, "")] * len(pairs)
        scores = self.model.predict(
            [(window, pairs[i][0]) for i, window in flat],
            apply_softmax=True,
            show_progress_bar=False,
            batch_size=32,
        )
        results = []
        for index, (claim, _) in enumerate(pairs):
            mine = [(w, s) for (i, w), s in zip(flat, scores, strict=True) if i == index]
            results.append(self._decide(claim, mine))
        return results

    def _decide(self, claim: str, scored: list) -> Judgement:
        if not scored:
            return Judgement("neutral", 0.0, "")
        # A figure that is not in the text cannot be supported by it, whatever the model says.
        figures = numbers(claim)
        sound = [(w, float(s[self.entailment])) for w, s in scored if figures <= numbers(w)]
        window, score = max(sound, key=lambda x: x[1], default=("", 0.0))
        if score >= self.supports_at:
            return Judgement("supports", score, window)
        against, score = max(
            (
                (w, float(s[self.contradiction]))
                for w, s in scored
                if _is_single(w) and _overlap(claim, w) >= 0.5 and _comparable(claim, w)
            ),
            key=lambda x: x[1],
            default=("", 0.0),
        )
        if score >= self.contradicts_at:
            return Judgement("contradicts", score, against)
        return Judgement("neutral", score, "")


class SimpleVerifier:
    """Compares words, numbers and negations. For tests, and as a baseline for the NLI model."""

    name = "word-overlap"

    def judge(self, pairs: list[tuple[str, str]]) -> list[Judgement]:
        return [self._judge(claim, text) for claim, text in pairs]

    @staticmethod
    def _judge(claim: str, text: str) -> Judgement:
        best = Judgement("neutral", 0.0, "")
        figures, negated = numbers(claim), bool(_NEGATION.search(claim))
        for window in _best_windows(claim, text):
            overlap = _overlap(claim, window)
            if overlap < 0.7:
                continue
            same_sense = negated == bool(_NEGATION.search(window))
            if same_sense and figures <= numbers(window):
                return Judgement("supports", overlap, window)
            differs = not same_sense or (figures and numbers(window))
            if overlap >= 0.75 and differs and _is_single(window) and _comparable(claim, window):
                best = Judgement("contradicts", overlap, window)
        return best


@lru_cache
def get_verifier() -> Verifier:
    settings = get_settings()
    if settings.models == "simple":
        return SimpleVerifier()
    try:
        return NeuralVerifier(settings.nli_model)
    except (ImportError, OSError) as error:
        if settings.models == "neural":
            raise
        log.warning("The NLI model is not available (%s). Using word overlap.", error)
        return SimpleVerifier()
