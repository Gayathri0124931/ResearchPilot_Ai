"""The research team as a LangGraph graph.

    planner -> supervisor -> researcher (one per task, in parallel) -> analyst -> fact checker
                  ^   |                                                               |
                  |   +-> writer -> report                                            |
                  +-------------------------------------------------------------------+

The supervisor is code, not a language model. It sends out the researchers, repeats tasks
that have no verified answer with a new search, and stops after a fixed number of rounds,
so a run always ends and its cost has an upper limit.
"""

import operator
import time
from collections.abc import Callable
from functools import lru_cache
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Send

from backend.agents import analyst, fact_checker, planner, researcher, writer
from backend.agents.context import RunContext, ignore_progress
from backend.config import TAVILY_CREDIT_USD, get_settings, llm_cost
from backend.llm.base import Brain
from backend.llm.baseline import BaselineBrain
from backend.schemas import Claim, Finding, Outcome, Plan, Report, SubTask, TaggedFinding
from backend.services.embeddings import Embedder, get_embedder
from backend.services.library import Library
from backend.services.verifier import Verifier, get_verifier
from backend.tools.web_search import Document, SearchProvider, TavilySearch


class State(TypedDict, total=False):
    question: str
    plan: Plan
    round: int
    open_tasks: list[SubTask]
    # Researchers finish at the same time, so their results are added together.
    results: Annotated[list[tuple[int, str, list[Finding]]], operator.add]
    findings_seen: int
    new_claims: list[Claim]
    claims: Annotated[list[Claim], operator.add]
    report: Report


class ResearchJob(TypedDict):
    task: SubTask
    round: int


def plan_node(state: State, runtime: Runtime[RunContext]) -> State:
    return {"plan": planner.make_plan(runtime.context, state["question"]), "round": 0, "findings_seen": 0}


def supervisor_node(state: State, runtime: Runtime[RunContext]) -> State:
    answered = {c.task_id for c in state.get("claims", []) if c.verdict != "unsupported"}
    open_tasks = [t for t in state["plan"].tasks if t.id not in answered]
    if state["round"] >= get_settings().max_rounds:
        open_tasks = []
    if open_tasks:
        names = ", ".join(t.id for t in open_tasks)
        message = f"Sending out researchers for {names}"
        if state["round"]:
            message = f"No verified answer yet for {names}. Searching again with other words"
        runtime.context.report_progress("Supervisor", message)
        return {"open_tasks": open_tasks, "round": state["round"] + 1}
    return {"open_tasks": []}


def assign(state: State) -> list[Send] | str:
    if not state["open_tasks"]:
        return "writer"
    return [Send("researcher", ResearchJob(task=t, round=state["round"])) for t in state["open_tasks"]]


def research_node(job: ResearchJob, runtime: Runtime[RunContext]) -> State:
    findings = researcher.research(runtime.context, job["task"], job["round"])
    return {"results": [(job["round"], job["task"].id, findings)]}


def analyst_node(state: State, runtime: Runtime[RunContext]) -> State:
    # Sorted, because the order in which parallel researchers finish is a coincidence.
    latest = sorted((r for r in state["results"] if r[0] == state["round"]), key=lambda r: r[1])
    number = state["findings_seen"]
    tagged = []
    for _, task_id, findings in latest:
        for finding in findings:
            number += 1
            tagged.append(TaggedFinding(id=f"F{number}", task_id=task_id, **finding.model_dump()))
    claims = analyst.analyse(runtime.context, state["question"], tagged, state.get("claims", []))
    return {"new_claims": claims, "findings_seen": number}


def check_node(state: State, runtime: Runtime[RunContext]) -> State:
    fact_checker.check(runtime.context, state["new_claims"])
    return {"claims": state["new_claims"]}


def write_node(state: State, runtime: Runtime[RunContext]) -> State:
    report = writer.write(runtime.context, state["question"], state["plan"], state.get("claims", []))
    return {"report": report}


@lru_cache
def build_graph():
    graph = StateGraph(State, context_schema=RunContext)
    graph.add_node("planner", plan_node)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("researcher", research_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("fact_checker", check_node)
    graph.add_node("writer", write_node)
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "supervisor")
    graph.add_conditional_edges("supervisor", assign, ["researcher", "writer"])
    graph.add_edge("researcher", "analyst")
    graph.add_edge("analyst", "fact_checker")
    graph.add_edge("fact_checker", "supervisor")
    graph.add_edge("writer", END)
    return graph.compile()


def make_brain(provider: str | None = None, embedder: Embedder | None = None) -> Brain:
    if (provider or get_settings().provider) == "gemini":
        from backend.llm.gemini import GeminiBrain

        return GeminiBrain()
    return BaselineBrain(embedder or get_embedder())


def run_research(
    question: str,
    *,
    documents: list[Document] = (),
    search: SearchProvider | None = None,
    brain: Brain | None = None,
    embedder: Embedder | None = None,
    verifier: Verifier | None = None,
    report_progress: Callable[[str, str], None] = ignore_progress,
) -> Outcome:
    """Answer a question. `documents` are the person's own files, used next to the search."""
    started = time.perf_counter()
    embedder = embedder or get_embedder()
    ctx = RunContext(
        brain=brain or make_brain(embedder=embedder),
        library=Library(embedder),
        search=search or TavilySearch(),
        verifier=verifier or get_verifier(),
        report_progress=report_progress,
    )
    try:
        for document in documents:
            ctx.library.add(document, kind="document")
        state = build_graph().invoke({"question": question}, context=ctx)
        sources = list(ctx.library.sources.values())
    finally:
        ctx.library.close()

    usage = ctx.brain.usage
    usage.search_credits = ctx.search_credits
    model_cost = llm_cost(ctx.brain.model, usage.tokens_in, usage.tokens_out)
    return Outcome(
        report=state["report"],
        plan=state["plan"],
        claims=state.get("claims", []),
        sources=sources,
        rounds=state["round"],
        quotes_rejected=ctx.quotes_rejected,
        sentences_replaced=ctx.sentences_replaced,
        model=ctx.brain.model,
        checker=ctx.verifier.name,
        usage=usage,
        cost_usd=None if model_cost is None else model_cost + ctx.search_credits * TAVILY_CREDIT_USD,
        seconds=round(time.perf_counter() - started, 2),
    )
