"""Data passed between the agents. Everything a language model returns is validated
against these models before it is used."""

from typing import Literal

from pydantic import BaseModel, Field


class SubTask(BaseModel):
    id: str = ""
    question: str = Field(min_length=3, description="One focused question to research")
    query: str = Field(min_length=2, description="Search query for it, 3 to 10 words")
    backup_query: str = Field(min_length=2, description="A differently worded query, used if the first fails")


class Plan(BaseModel):
    title: str = Field(min_length=3, max_length=150, description="Short title for the report")
    tasks: list[SubTask] = Field(min_length=1, max_length=6)


class Source(BaseModel):
    id: str
    title: str
    publisher: str
    url: str | None = None
    kind: Literal["web", "document"] = "web"


class Passage(BaseModel):
    source_id: str
    text: str
    score: float


class Finding(BaseModel):
    """One fact a researcher took from one source, with the words it rests on."""

    claim: str = Field(min_length=5, max_length=500)
    source_id: str
    quote: str = Field(min_length=5, description="The exact words from the source that support the claim")


class Findings(BaseModel):
    findings: list[Finding] = Field(default_factory=list, max_length=10)


class TaggedFinding(Finding):
    id: str
    task_id: str


class MergedClaim(BaseModel):
    text: str = Field(min_length=5, max_length=500)
    finding_ids: list[str] = Field(min_length=1)


class Disagreement(BaseModel):
    description: str = Field(min_length=5, max_length=400)
    finding_ids: list[str] = Field(min_length=2)


class Analysis(BaseModel):
    claims: list[MergedClaim]
    disagreements: list[Disagreement] = []


class Evidence(BaseModel):
    source_id: str
    quote: str


class Claim(BaseModel):
    """A statement for the report and what the fact checker decided about it."""

    id: str
    task_id: str
    text: str
    evidence: list[Evidence]
    verdict: Literal["supported", "disputed", "unsupported"] = "unsupported"
    score: float = 0.0
    contradicted_by: list[Evidence] = []


class Sentence(BaseModel):
    text: str = Field(min_length=3, max_length=700)
    claim_ids: list[str] = Field(description="IDs of every claim this sentence relies on")


class DraftSection(BaseModel):
    heading: str = Field(min_length=2, max_length=120)
    sentences: list[Sentence]


class DraftRow(BaseModel):
    cells: list[str]
    claim_ids: list[str]


class DraftTable(BaseModel):
    caption: str
    columns: list[str] = Field(min_length=2, max_length=6)
    rows: list[DraftRow]


class Draft(BaseModel):
    summary: list[Sentence]
    sections: list[DraftSection]
    table: DraftTable | None = Field(
        default=None, description="Only when several items share the same attributes. Otherwise null."
    )


class Reference(BaseModel):
    number: int
    source: Source
    quotes: list[str]


class ReportSentence(BaseModel):
    text: str
    citations: list[int]
    disputed: bool = False


class Section(BaseModel):
    heading: str
    sentences: list[ReportSentence]


class TableRow(BaseModel):
    cells: list[str]
    citations: list[int]


class Table(BaseModel):
    caption: str
    columns: list[str]
    rows: list[TableRow]


class DisputedPoint(BaseModel):
    statement: str
    citations: list[int]
    against: str
    against_citations: list[int]


class Report(BaseModel):
    title: str
    question: str
    summary: list[ReportSentence]
    sections: list[Section]
    table: Table | None = None
    disputed: list[DisputedPoint] = []
    unanswered: list[str] = []
    references: list[Reference] = []


class Usage(BaseModel):
    llm_calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    search_credits: int = 0


class Outcome(BaseModel):
    """Everything one research run produced."""

    report: Report
    plan: Plan
    claims: list[Claim]
    sources: list[Source]
    rounds: int
    quotes_rejected: int  # findings whose quote was not in the source
    sentences_replaced: int  # sentences the claims did not support
    model: str
    checker: str
    usage: Usage
    cost_usd: float | None
    seconds: float
