"""Analyst agent: merges what the researchers found and notes where sources disagree."""

from backend.agents.context import RunContext
from backend.schemas import Claim, Evidence, TaggedFinding


def analyse(ctx: RunContext, question: str, findings: list[TaggedFinding], known: list[Claim]) -> list[Claim]:
    """Returns only new claims. `known` are the claims of earlier rounds."""
    if not findings:
        return []
    analysis = ctx.brain.analyse(question, findings)
    by_id = {f.id: f for f in findings}
    claims: list[Claim] = []
    claim_of: dict[str, Claim] = {}
    seen = {c.text for c in known}
    for merged in analysis.claims:
        ids = [i for i in dict.fromkeys(merged.finding_ids) if i in by_id]
        if not ids or merged.text in seen:
            continue  # rests on findings that do not exist, or repeats an earlier claim
        seen.add(merged.text)
        evidence = {(by_id[i].source_id, by_id[i].quote): None for i in ids}  # keeps the order
        claim = Claim(
            id=f"C{len(known) + len(claims) + 1}",
            task_id=by_id[ids[0]].task_id,
            text=merged.text,
            evidence=[Evidence(source_id=source, quote=quote) for source, quote in evidence],
        )
        claims.append(claim)
        for i in ids:
            claim_of.setdefault(i, claim)

    for disagreement in analysis.disagreements:
        involved = [i for i in disagreement.finding_ids if i in claim_of]
        for one in involved:
            for other in involved:
                a, b = by_id[one], by_id[other]
                if claim_of[one] is not claim_of[other] and a.source_id != b.source_id:
                    _add_conflict(claim_of[one], Evidence(source_id=b.source_id, quote=b.quote))
    ctx.report_progress("Analyst", f"{len(findings)} facts merged into {len(claims)} claims")
    return claims


def _add_conflict(claim: Claim, evidence: Evidence) -> None:
    if evidence not in claim.contradicted_by:
        claim.contradicted_by.append(evidence)
