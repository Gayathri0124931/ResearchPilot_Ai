"""The research team, with scripted model answers in place of a real language model."""

import pytest

from backend.llm.base import LLMError
from backend.llm.baseline import BaselineBrain
from backend.schemas import (
    Analysis,
    Disagreement,
    Draft,
    DraftRow,
    DraftSection,
    DraftTable,
    Finding,
    Findings,
    MergedClaim,
    Plan,
    Sentence,
    SubTask,
    Usage,
)
from backend.tools.web_search import Document, NoSearch, SearchError
from backend.workflows.research_graph import run_research

SALES = "Voltari sold 76,000 scooters in 2024."
STAFF = "The Voltari factory employs 2,300 people."
WEB = [
    Document("Profile", f"{SALES} {STAFF} It was founded in Port Calden.", "Motor Ledger", "https://a.example/1"),
    Document(
        "Market",
        "In 2024, Voltari sold 76,000 scooters. Nothing else changed.",
        "Daily",
        "https://b.example/2",
    ),
]


class FakeSearch:
    name, credits_per_search = "fake", 1

    def __init__(self, documents):
        self.documents, self.queries = documents, []

    def search(self, query):
        self.queries.append(query)
        return self.documents


def task(question="How many scooters did Voltari sell in 2024?", query="first", backup="second"):
    return SubTask(question=question, query=query, backup_query=backup)


class Script:
    """Each part of the script can be replaced in a test."""

    model = "script"

    def __init__(self, tasks=None, findings=None, analysis=None, draft=None):
        self.usage = Usage()
        self.tasks = tasks or [task()]
        self.findings = findings if findings is not None else [Finding(claim=SALES, source_id="S1", quote=SALES)]
        self.analysis, self.draft, self.written_from = analysis, draft, None

    def plan(self, question, max_tasks):
        return Plan(title="Report", tasks=[t.model_copy() for t in self.tasks])

    def extract(self, task, passages, sources):
        return Findings(findings=self.findings(task) if callable(self.findings) else self.findings)

    def analyse(self, question, findings):
        return self.analysis or Analysis(claims=[MergedClaim(text=f.claim, finding_ids=[f.id]) for f in findings])

    def write(self, question, plan, claims, unanswered):
        self.written_from = claims
        return self.draft or Draft(
            summary=[], sections=[DraftSection(heading="All", sentences=[
                Sentence(text=c.text, claim_ids=[c.id]) for c in claims
            ])]
        )  # fmt: skip


def go(brain, search=None, **kwargs):
    return run_research("Tell me about Voltari", brain=brain, search=search or FakeSearch(WEB), **kwargs)


def texts(report):
    return [s.text for section in report.sections for s in section.sentences]


def test_a_second_source_that_confirms_a_claim_is_cited_too():
    outcome = go(Script())
    [sentence] = outcome.report.sections[0].sentences
    assert (sentence.text, sentence.citations) == (SALES, [1, 2])
    assert [r.source.publisher for r in outcome.report.references] == ["Motor Ledger", "Daily"]


def test_invented_quotes_and_sources_are_rejected():
    fakes = [
        Finding(claim=SALES, source_id="S1", quote="Voltari sold 99,000 scooters"),
        Finding(claim=SALES, source_id="S9", quote=SALES),
    ]
    outcome = go(Script(findings=fakes))
    assert outcome.quotes_rejected == 4  # two findings in each of two rounds
    assert outcome.claims == [] and outcome.report.sections == []
    assert outcome.report.unanswered == ["How many scooters did Voltari sell in 2024?"]


def test_a_claim_that_twists_a_real_quote_is_not_reported():
    twisted = Finding(claim="Voltari sold 96,000 scooters in 2024.", source_id="S1", quote=SALES)
    outcome = go(Script(findings=[twisted]))
    assert {c.verdict for c in outcome.claims} == {"unsupported"}
    assert texts(outcome.report) == []


def test_failed_tasks_are_searched_again_with_the_other_query():
    tasks = [task(), task("How many people work at the Voltari factory?", "staff", "employees")]
    found = {tasks[0].question: [Finding(claim=SALES, source_id="S1", quote=SALES)]}
    search = FakeSearch(WEB)
    outcome = go(Script(tasks=tasks, findings=lambda t: found.get(t.question, [])), search)
    assert sorted(search.queries) == ["employees", "first", "staff"]
    assert outcome.rounds == 2
    assert outcome.usage.search_credits == 3
    assert outcome.report.unanswered == [tasks[1].question]


def test_conflicting_sources_are_shown_side_by_side():
    one, two = "Voltari opens the Dorsal factory in 2026.", "Voltari opens the Dorsal factory in 2027."
    search = FakeSearch(
        [Document("A", one, "Ledger", "https://a.example"), Document("B", two, "Herald", "https://b.example")]
    )
    outcome = go(Script(findings=[Finding(claim=one, source_id="S1", quote=one)]), search)
    [point] = outcome.report.disputed
    assert (point.statement, point.against) == (one, two)
    assert point.citations != point.against_citations
    assert outcome.report.sections[0].sentences[0].disputed


def test_disagreement_named_by_the_analyst_needs_two_sources():
    both = [
        Finding(claim=SALES, source_id="S1", quote=SALES),
        Finding(claim=STAFF, source_id="S1", quote=STAFF),
    ]
    analysis = Analysis(
        claims=[MergedClaim(text=SALES, finding_ids=["F1"]), MergedClaim(text=STAFF, finding_ids=["F2"])],
        disagreements=[Disagreement(description="They differ", finding_ids=["F1", "F2"])],
    )
    assert go(Script(findings=both, analysis=analysis)).report.disputed == []


def draft(*sentences, table=None):
    return Draft(summary=[], sections=[DraftSection(heading="All", sentences=list(sentences))], table=table)


def test_a_sentence_that_says_more_than_its_claims_is_replaced():
    written = draft(Sentence(text="Voltari sold 76,000 scooters in 2024 thanks to 500 new shops.", claim_ids=["C1"]))
    outcome = go(Script(draft=written))
    assert texts(outcome.report) == [SALES]
    assert outcome.sentences_replaced == 1


def test_sentences_without_a_real_claim_are_removed():
    written = draft(
        Sentence(text="Scooters are popular.", claim_ids=[]),
        Sentence(text="Everybody knows Voltari.", claim_ids=["C99"]),
        Sentence(text=SALES, claim_ids=["C1"]),
    )
    assert texts(go(Script(draft=written)).report) == [SALES]


def test_an_empty_draft_does_not_lose_the_checked_claims():
    assert texts(go(Script(draft=draft())).report) == [SALES]


def test_table_rows_with_invented_cells_are_dropped():
    findings = [Finding(claim=c, source_id="S1", quote=c) for c in (SALES, STAFF)]
    rows = [
        DraftRow(cells=["Scooters sold in 2024", "76,000"], claim_ids=["C1"]),
        DraftRow(cells=["People at the factory", "2,300"], claim_ids=["C2"]),
        DraftRow(cells=["Profit", "12 million"], claim_ids=["C1"]),
    ]
    table = DraftTable(caption="Voltari", columns=["Measure", "Value"], rows=rows)
    outcome = go(Script(findings=findings, draft=draft(Sentence(text=SALES, claim_ids=["C1"]), table=table)))
    assert [r.cells[1] for r in outcome.report.table.rows] == ["76,000", "2,300"]


def test_research_in_own_documents_only():
    outcome = run_research(
        "Tell me about Voltari",
        documents=[Document("notes.pdf", SALES, "Your document", None)],
        search=NoSearch(),
        brain=Script(),
    )
    assert outcome.report.references[0].source.kind == "document"
    assert outcome.usage.search_credits == 0


class BrokenSearch(FakeSearch):
    def search(self, query):
        raise SearchError("Tavily refused the search")


def test_broken_search_stops_the_run_unless_there_are_documents():
    with pytest.raises(SearchError):
        go(Script(), BrokenSearch([]))
    outcome = go(Script(), BrokenSearch([]), documents=[Document("notes.pdf", SALES, "Your document", None)])
    assert texts(outcome.report) == [SALES]


def test_model_failure_is_not_hidden():
    class Broken(Script):
        def analyse(self, question, findings):
            raise LLMError("Gemini did not answer: the usage limit is reached")

    with pytest.raises(LLMError, match="usage limit"):
        go(Broken())


def test_baseline_answers_a_two_part_question(corpus, embedder):
    outcome = run_research(
        "Who built the Port Calden desalination plant, and how much did it cost?",
        search=corpus,
        brain=BaselineBrain(embedder),
    )
    assert len(outcome.plan.tasks) == 2
    assert any("Aquenta and cost 410 million" in t for t in texts(outcome.report))
