"""A baseline that is not a language model.

It copies the sentences that are closest to the question out of the sources. It needs no
key, keeps the tests repeatable, and shows how much a language model really adds.
"""

import re

from backend.schemas import (
    Analysis,
    Claim,
    Draft,
    DraftSection,
    Finding,
    Findings,
    MergedClaim,
    Passage,
    Plan,
    Sentence,
    Source,
    SubTask,
    TaggedFinding,
    Usage,
)
from backend.services.embeddings import Embedder
from backend.tools.text import content_words, sentences

MAX_PER_TASK = 3
# Where one question ends and the next begins: "Who built it, and how much did it cost?"
_BORDER = re.compile(r"[?;.]\s+|,?\s+and\s+(?=(?:how|what|who|when|where|why|which|is|did|does)\b)", re.I)


class BaselineBrain:
    model = "extractive-baseline"

    def __init__(self, embedder: Embedder):
        self.embedder = embedder
        self.usage = Usage()

    def plan(self, question: str, max_tasks: int) -> Plan:
        parts = [
            p.strip(" ,.?")
            for p in re.split(r"[?;]\s+|\.\s+|,?\s+and\s+(?=how|what|who|when|where|why|which|is|did|does)", question)
        ]
        parts = [p for p in parts if content_words(p)][:max_tasks] or [question]
        tasks = []
        for part in parts:
            # A later part often leaves out the subject: "... and how much did it cost?"
            query = part if part == parts[0] else f"{part} ({parts[0]})"
            tasks.append(SubTask(question=query, query=query[:300], backup_query=question[:300]))
        return Plan(title=question.strip(" ?")[:150], tasks=tasks)

    def extract(self, task: SubTask, passages: list[Passage], sources: dict[str, Source]) -> Findings:
        candidates = list({s: p.source_id for p in passages for s in sentences(p.text) if 20 <= len(s) <= 400}.items())
        if not candidates:
            return Findings()
        scores = self.embedder.encode([s for s, _ in candidates]) @ self.embedder.encode([task.question])[0]
        best = sorted(zip(scores, candidates, strict=True), key=lambda x: -x[0])[:MAX_PER_TASK]
        return Findings(
            findings=[
                Finding(claim=text, source_id=source_id, quote=text)
                for score, (text, source_id) in best
                if score >= self.embedder.relevant
            ]
        )

    def analyse(self, question: str, findings: list[TaggedFinding]) -> Analysis:
        merged: dict[frozenset, MergedClaim] = {}
        for finding in findings:
            key = frozenset(content_words(finding.claim))
            if key in merged:
                merged[key].finding_ids.append(finding.id)
            else:
                merged[key] = MergedClaim(text=finding.claim, finding_ids=[finding.id])
        return Analysis(claims=list(merged.values()))

    def write(self, question: str, plan: Plan, claims: list[Claim], unanswered: list[str]) -> Draft:
        sections = []
        for task in plan.tasks:
            mine = [Sentence(text=c.text, claim_ids=[c.id]) for c in claims if c.task_id == task.id]
            heading = task.question.split(" (")[0]
            if mine:
                sections.append(DraftSection(heading=heading[:1].upper() + heading[1:120], sentences=mine))
        return Draft(summary=[s.sentences[0] for s in sections][:3], sections=sections)
