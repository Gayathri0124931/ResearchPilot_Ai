"""Runs research in the background, because a report takes longer than a web request should."""

import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import func, select, update

from backend.config import get_settings
from backend.database.models import Event, ResearchRun, Status, UploadedDocument
from backend.database.session import get_sessions
from backend.llm.base import LLMError
from backend.tools.web_search import Document, NoSearch, SearchError, TavilySearch
from backend.workflows.research_graph import run_research

log = logging.getLogger(__name__)
MAX_WAITING = 10
_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="research")
_start_lock = threading.Lock()


class TooBusy(Exception):
    """Too many runs are waiting."""


def start(question: str, use_web: bool, document_ids: list[str]) -> str:
    with _start_lock, get_sessions()() as db:
        active = db.scalar(
            select(func.count()).select_from(ResearchRun).where(ResearchRun.status.in_([Status.QUEUED, Status.RUNNING]))
        )
        if active >= MAX_WAITING:
            raise TooBusy
        run = ResearchRun(question=question, use_web=use_web, document_ids=document_ids)
        db.add(run)
        db.commit()
        run_id = run.id
    _pool.submit(_work, run_id)
    return run_id


def close_interrupted_runs() -> None:
    """After a restart nobody works on the old runs any more, so say so."""
    with get_sessions()() as db:
        db.execute(
            update(ResearchRun)
            .where(ResearchRun.status.in_([Status.QUEUED, Status.RUNNING]))
            .values(status=Status.FAILED, error="The server was restarted. Please start the research again.")
        )
        db.commit()


def _work(run_id: str) -> None:
    sessions = get_sessions()

    def report_progress(agent: str, message: str) -> None:
        with sessions() as db:
            db.add(Event(run_id=run_id, agent=agent, message=message))
            db.commit()

    def finish(**values) -> None:
        with sessions() as db:
            db.execute(update(ResearchRun).where(ResearchRun.id == run_id).values(**values))
            db.commit()

    try:
        finish(status=Status.RUNNING)
        with sessions() as db:
            run = db.get(ResearchRun, run_id)
            files = db.scalars(select(UploadedDocument).where(UploadedDocument.id.in_(run.document_ids)))
            documents = [Document(f.name, f.text, "Your document", None) for f in files]
        outcome = run_research(
            run.question,
            documents=documents,
            search=TavilySearch() if run.use_web else NoSearch(),
            report_progress=report_progress,
        )
        finish(status=Status.DONE, outcome=outcome.model_dump(mode="json"))
    except (LLMError, SearchError) as error:
        finish(status=Status.FAILED, error=str(error)[:400])
    except Exception:
        log.exception("Research run %s failed", run_id)
        finish(status=Status.FAILED, error="Something went wrong on the server. Please try again.")


def web_search_available() -> bool:
    return get_settings().tavily_api_key is not None
