"""Research agent: works on one task. Several run at the same time."""

from backend.agents.context import RunContext
from backend.config import get_settings
from backend.schemas import Finding, SubTask
from backend.tools.web_search import SearchError


def research(ctx: RunContext, task: SubTask, attempt: int) -> list[Finding]:
    query = task.query if attempt == 1 else task.backup_query
    try:
        documents = ctx.search.search(query)
        with ctx.lock:
            ctx.search_credits += ctx.search.credits_per_search
    except SearchError as error:
        if not ctx.library.sources:
            raise
        ctx.report_progress("Researcher", f"{task.id}: {error}. Continuing with the sources found so far")
        documents = []
    for document in documents:
        ctx.library.add(document)

    passages = ctx.library.search(task.question, get_settings().passages_per_task)
    if not passages:
        ctx.report_progress("Researcher", f"{task.id}: no sources found")
        return []
    found = ctx.brain.extract(task, passages, ctx.library.sources).findings

    # A model can misquote or invent a source, so each quote is looked up in the original text.
    offered = {p.source_id for p in passages}
    genuine = [f for f in found if f.source_id in offered and ctx.library.contains(f.source_id, f.quote)]
    with ctx.lock:
        ctx.quotes_rejected += len(found) - len(genuine)
    used = len({f.source_id for f in genuine})
    ctx.report_progress(
        "Researcher",
        f"{task.id}: {len(genuine)} {'fact' if len(genuine) == 1 else 'facts'} from "
        f"{used} {'source' if used == 1 else 'sources'}",
    )
    return genuine
