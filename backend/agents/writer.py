"""Writer agent: turns checked claims into a report, and checks its own sentences."""

from backend.agents.context import RunContext
from backend.schemas import (
    Claim,
    DisputedPoint,
    Draft,
    DraftSection,
    DraftTable,
    Plan,
    Reference,
    Report,
    ReportSentence,
    Section,
    Sentence,
    Table,
    TableRow,
)
from backend.tools.text import content_words, numbers


class Numbering:
    """Gives sources the numbers [1], [2], ... in the order in which they are first cited."""

    def __init__(self):
        self.numbers: dict[str, int] = {}
        self.quotes: dict[str, list[str]] = {}

    def cite(self, evidence) -> list[int]:
        for item in evidence:
            self.numbers.setdefault(item.source_id, len(self.numbers) + 1)
            quotes = self.quotes.setdefault(item.source_id, [])
            if item.quote not in quotes:
                quotes.append(item.quote)
        return sorted({self.numbers[item.source_id] for item in evidence})


def write(ctx: RunContext, question: str, plan: Plan, claims: list[Claim]) -> Report:
    usable = [c for c in claims if c.verdict != "unsupported"]
    answered = {c.task_id for c in usable}
    unanswered = [t.question for t in plan.tasks if t.id not in answered]
    if not usable:
        ctx.report_progress("Writer", "No claim could be verified, so there is nothing to report")
        return Report(title=plan.title, question=question, summary=[], sections=[], unanswered=unanswered)

    draft = _keep_supported(ctx, ctx.brain.write(question, plan, usable, unanswered), usable)
    by_id = {c.id: c for c in usable}
    numbering = Numbering()

    def finish(sentence: Sentence) -> ReportSentence:
        used = [by_id[i] for i in sentence.claim_ids]
        evidence = [e for c in used for e in [*c.evidence, *c.contradicted_by]]
        return ReportSentence(
            text=sentence.text,
            citations=numbering.cite(evidence),
            disputed=any(c.verdict == "disputed" for c in used),
        )

    summary = [finish(s) for s in draft.summary]
    sections = [
        Section(heading=s.heading, sentences=[finish(x) for x in s.sentences]) for s in draft.sections if s.sentences
    ]
    table = _build_table(draft.table, by_id, numbering)
    disputed = [
        DisputedPoint(
            statement=c.text,
            citations=numbering.cite(c.evidence),
            against=e.quote,
            against_citations=numbering.cite([e]),
        )
        for c in usable
        for e in c.contradicted_by[:1]
    ]
    references = [
        Reference(number=n, source=ctx.library.sources[i], quotes=numbering.quotes[i])
        for i, n in numbering.numbers.items()
    ]
    ctx.report_progress("Writer", f"Report finished with {len(references)} cited sources")
    return Report(
        title=plan.title,
        question=question,
        summary=summary,
        sections=sections,
        table=table,
        disputed=disputed,
        unanswered=unanswered,
        references=references,
    )


def _claim_words(claims: list[Claim]) -> str:
    """All that the claims say, as one long sentence for the verifier."""
    parts = [c.text for c in claims] + [e.quote for c in claims for e in c.contradicted_by]
    return "; ".join(" ".join(p.split()).rstrip(".!?") for p in parts) + "."


def _keep_supported(ctx: RunContext, draft: Draft, claims: list[Claim]) -> Draft:
    """Replace each sentence that says more than its claims with the claims themselves."""
    by_id = {c.id: c for c in claims}
    exact = {" ".join(c.text.split()): c.id for c in claims}
    groups = [draft.summary, *(s.sentences for s in draft.sections)]
    for sentence in (s for group in groups for s in group):
        sentence.claim_ids = [i for i in dict.fromkeys(sentence.claim_ids) if i in by_id]
    to_check = [
        s for group in groups for s in group if s.claim_ids and exact.get(" ".join(s.text.split())) not in s.claim_ids
    ]
    judgements = ctx.verifier.judge([(s.text, _claim_words([by_id[i] for i in s.claim_ids])) for s in to_check])
    rejected = {id(s) for s, j in zip(to_check, judgements, strict=True) if j.label != "supports"}

    def clean(group: list[Sentence]) -> list[Sentence]:
        kept: list[Sentence] = []
        for sentence in group:
            if not sentence.claim_ids:
                ctx.sentences_replaced += 1  # it cites nothing, so it is left out
            elif id(sentence) in rejected:
                ctx.sentences_replaced += 1
                kept += [Sentence(text=by_id[i].text, claim_ids=[i]) for i in sentence.claim_ids]
            else:
                kept.append(sentence)
        seen: set[str] = set()
        return [s for s in kept if not (s.text in seen or seen.add(s.text))]

    draft.summary = clean(draft.summary)
    for section in draft.sections:
        section.sentences = clean(section.sentences)
    if not any(s.sentences for s in draft.sections):
        # Never lose checked facts because the draft was poor.
        everything = [Sentence(text=c.text, claim_ids=[c.id]) for c in claims]
        draft.sections = [DraftSection(heading="Findings", sentences=everything)]
    return draft


def _build_table(draft: DraftTable | None, by_id: dict[str, Claim], numbering: Numbering) -> Table | None:
    """Keep only rows whose words and numbers all appear in the claims they cite."""
    if draft is None:
        return None
    rows = []
    for row in draft.rows:
        claims = [by_id[i] for i in row.claim_ids if i in by_id]
        if not claims or len(row.cells) != len(draft.columns):
            continue
        source = " ".join([_claim_words(claims), draft.caption, *draft.columns])
        filled = " ".join(c for c in row.cells if c.strip().lower() not in ("", "-", "n/a", "not stated"))
        if numbers(filled) <= numbers(source) and content_words(filled) <= content_words(source):
            evidence = [e for c in claims for e in c.evidence]
            rows.append(TableRow(cells=row.cells, citations=numbering.cite(evidence)))
    return Table(caption=draft.caption, columns=draft.columns, rows=rows) if len(rows) >= 2 else None
