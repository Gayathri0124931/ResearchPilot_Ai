"""Fact checker agent: tests every claim against its sources, then against the others."""

from backend.agents.context import RunContext
from backend.schemas import Claim, Evidence

OTHER_PASSAGES = 4


def check(ctx: RunContext, claims: list[Claim]) -> None:
    """Set the verdict of each claim. Evidence that does not support it is removed."""
    # 1. Does each cited source really say this?
    cited = [(claim, evidence) for claim in claims for evidence in claim.evidence]
    judgements = ctx.verifier.judge([(c.text, ctx.library.context(e.source_id, e.quote)) for c, e in cited])
    for claim in claims:
        claim.evidence = []
    for (claim, evidence), judgement in zip(cited, judgements, strict=True):
        if judgement.label == "supports":
            claim.evidence.append(evidence)
            claim.score = max(claim.score, round(judgement.score, 3))

    # 2. Do the other sources confirm it or contradict it?
    supported = [c for c in claims if c.evidence]
    others = [
        (claim, passage)
        for claim in supported
        for passage in ctx.library.search(claim.text, OTHER_PASSAGES, exclude={e.source_id for e in claim.evidence})
    ]
    judgements = ctx.verifier.judge([(c.text, p.text) for c, p in others])
    for (claim, passage), judgement in zip(others, judgements, strict=True):
        target = {"supports": claim.evidence, "contradicts": claim.contradicted_by}.get(judgement.label)
        if target is not None and passage.source_id not in {e.source_id for e in target}:
            target.append(Evidence(source_id=passage.source_id, quote=judgement.window))

    for claim in claims:
        if not claim.evidence:
            claim.verdict = "unsupported"
        else:
            claim.verdict = "disputed" if claim.contradicted_by else "supported"
    if claims:
        count = {v: sum(c.verdict == v for c in claims) for v in ("supported", "disputed", "unsupported")}
        ctx.report_progress("Fact checker", ", ".join(f"{n} {verdict}" for verdict, n in count.items() if n))
