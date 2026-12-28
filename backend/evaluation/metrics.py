"""Benchmark metrics. Pure functions, so that they can be tested on their own."""

import math
from collections.abc import Sequence

from backend.schemas import Report
from backend.tools.text import squash


def ratio(hits: Sequence[bool]) -> dict:
    """A share with its 95% Wilson confidence interval. With 50 questions the interval is
    wide, and a result without it looks more exact than it is."""
    total, good = len(hits), sum(hits)
    if not total:
        return {"value": None, "good": 0, "total": 0, "low": None, "high": None}
    z, p = 1.96, good / total
    centre = p + z * z / (2 * total)
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    scale = 1 + z * z / total
    low, high = max(0.0, (centre - margin) / scale), min(1.0, (centre + margin) / scale)
    return {"value": p, "good": good, "total": total, "low": low, "high": high}


def percentile(values: Sequence[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


def states(text: str, fact: dict) -> bool:
    """Does the sentence state the fact? Every group needs one of its wordings."""
    text = squash(text)
    return all(any(squash(option) in text for option in group) for group in fact["match"])


def report_statements(report: Report) -> list[dict]:
    """Every sentence and table row, with the documents it cites."""
    document = {r.number: (r.source.url or r.source.title).rsplit("/", 1)[-1] for r in report.references}
    items = [*report.summary, *(s for section in report.sections for s in section.sentences)]
    rows = [{"text": s.text, "documents": [document[n] for n in s.citations], "disputed": s.disputed} for s in items]
    if report.table:
        header = " ".join(report.table.columns)
        rows += [
            {
                "text": f"{header} {' '.join(r.cells)}",
                "documents": [document[n] for n in r.citations],
                "disputed": False,
            }
            for r in report.table.rows
        ]
    return rows


def found_facts(statements: list[dict], wanted: list[str], facts: dict) -> list[str]:
    return [f for f in wanted if any(states(s["text"], facts[f]) for s in statements)]


def judge_citations(statements: list[dict], wanted: list[str], facts: dict) -> list[bool]:
    """For each citation behind a known fact: does that document really state the fact?

    The answer key was written with the documents, so this does not rely on the fact
    checker, which would only confirm its own opinion. A disputed sentence also cites the
    documents of the other version, and those count as correct."""
    verdicts = []
    for statement in statements:
        stated = [f for f in wanted if states(statement["text"], facts[f])]
        if not stated:
            continue
        right = {d for f in (wanted if statement["disputed"] else stated) for d in facts[f]["documents"]}
        verdicts += [d in right for d in statement["documents"]]
    return verdicts


def is_real_conflict(point: tuple[str, str], conflicts: list[list[str]], facts: dict) -> bool:
    """Do the two statements give the two versions of a conflict that is in the collection?"""
    one, two = point
    return any(
        (states(one, facts[a]) and states(two, facts[b])) or (states(one, facts[b]) and states(two, facts[a]))
        for a, b in conflicts
    )
