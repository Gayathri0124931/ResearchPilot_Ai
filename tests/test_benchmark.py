"""The benchmark data and its arithmetic."""

import json

from backend.config import ROOT
from backend.evaluation import benchmark as b
from backend.evaluation import metrics as m
from backend.llm.base import LLMError
from backend.services.verifier import SimpleVerifier


def test_every_fact_is_stated_in_the_documents_it_lists():
    texts = {p.stem: p.read_text("utf-8") for p in (ROOT / "datasets/corpus").glob("*.md")}
    for name, fact in b.load_facts().items():
        for document in fact["documents"]:
            assert m.states(texts[document], fact), f"{name} is not in {document}"


def test_benchmark_questions_are_usable():
    test, dev, facts = b.load("benchmark"), b.load("benchmark_dev"), b.load_facts()
    assert len(test) >= 50
    assert len({r["question"] for r in test + dev}) == len(test + dev)
    assert {r["type"] for r in test} == set(b.KINDS)
    for row in test + dev:
        assert set(row["facts"]) <= set(facts)
        assert bool(row["facts"]) == (row["type"] != "unanswerable")
    claims = [r["claim"] for r in b.load("claims") + b.load("claims_dev")]
    assert len(set(claims)) == len(claims)


def test_citation_precision_uses_the_answer_key():
    facts = {
        "x": {"match": [["76,000"], ["voltari", "company"]], "documents": ["a"]},
        "y": {"match": [["2027"]], "documents": ["b"]},
    }
    said = {"text": "Voltari sold 76,000 scooters", "documents": ["a", "b"], "disputed": False}
    assert m.found_facts([said], ["x", "y"], facts) == ["x"]
    assert m.judge_citations([said], ["x", "y"], facts) == [True, False]
    assert m.judge_citations([{**said, "disputed": True}], ["x", "y"], facts) == [True, True]
    assert m.judge_citations([{**said, "text": "Nothing known"}], ["x", "y"], facts) == []


def test_only_known_contradictions_count_as_conflicts():
    facts, conflicts = b.load_facts(), b.load_conflicts()
    early = "Voltari will open its second factory in Dorsal in 2026."
    late = "The Dorsal factory opens in 2027."
    assert m.is_real_conflict((early, late), conflicts, facts)
    assert m.is_real_conflict((late, early), conflicts, facts)
    assert not m.is_real_conflict((early, early), conflicts, facts)


def test_ratio_has_a_confidence_interval():
    r = m.ratio([True] * 9 + [False])
    assert (r["value"], round(r["low"], 3), round(r["high"], 3)) == (0.9, 0.596, 0.982)
    assert m.ratio([])["value"] is None


def test_baseline_on_the_whole_benchmark(corpus, embedder, verifier):
    rows = b.load("benchmark")
    results, stopped = b.run(rows, {}, 0, lambda r: b.ask(r, "baseline", corpus, embedder, verifier))
    assert (len(results), stopped) == (50, None)
    summary = b.summarise(results, 50, None, "extractive-baseline")
    assert summary["facts_found"]["value"] > 0.5  # catches regressions
    assert summary["citation_precision"]["value"] > 0.9
    summary |= {
        "embedder": embedder.name,
        "checker": b.check_verifier(verifier, "claims"),
        "word_overlap_checker": b.check_verifier(SimpleVerifier(), "claims"),
    }
    json.dumps(summary)
    assert "is not a language model" in b.to_markdown(summary, results)


def test_a_stopped_run_can_be_continued():
    rows, asked = b.load("benchmark")[:5], []

    def limited(row):
        asked.append(row["id"])
        if len(asked) == 4:
            raise LLMError("the usage limit is reached")
        return {"id": row["id"], "question": row["question"]}

    first, stopped = b.run(rows, {}, 0, limited)
    assert len(first) == 3 and "limit" in stopped
    second, stopped = b.run(rows, {r["id"]: r for r in first}, 0, limited)
    assert [r["id"] for r in second] == [r["id"] for r in rows] and stopped is None
    assert asked == ["Q01", "Q02", "Q03", "Q04", "Q04", "Q05"]
