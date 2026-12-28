"""What the agents ask of a language model."""

from typing import Protocol

from backend.schemas import (
    Analysis,
    Claim,
    Draft,
    Findings,
    Passage,
    Plan,
    Source,
    SubTask,
    TaggedFinding,
    Usage,
)


class LLMError(Exception):
    """The model could not be reached or gave no usable answer."""


class Brain(Protocol):
    model: str
    usage: Usage

    def plan(self, question: str, max_tasks: int) -> Plan: ...

    def extract(self, task: SubTask, passages: list[Passage], sources: dict[str, Source]) -> Findings: ...

    def analyse(self, question: str, findings: list[TaggedFinding]) -> Analysis: ...

    def write(self, question: str, plan: Plan, claims: list[Claim], unanswered: list[str]) -> Draft: ...
