"""FastAPI application. Start it with `uvicorn backend.main:app`.

There are no user accounts: the app is made to run on your own computer, or behind a
password as described in docs/DEPLOY_AWS.md.
"""

import json
import logging
import re
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.config import ROOT, get_settings
from backend.database.models import ResearchRun, Status, UploadedDocument
from backend.database.session import Base, get_sessions
from backend.schemas import Outcome
from backend.services import jobs
from backend.services.embeddings import get_embedder
from backend.services.report_file import to_docx
from backend.services.verifier import get_verifier
from backend.tools.document_reader import MAX_BYTES, DocumentError, read_document

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    with get_sessions()() as db:
        Base.metadata.create_all(db.get_bind())
    jobs.close_interrupted_runs()
    get_embedder()  # load the models now, not during the first question
    get_verifier()
    yield


app = FastAPI(
    title="ResearchPilot AI",
    version="1.0.0",
    contact={"name": "Atmakuri Sai Gayathri", "url": "https://github.com/Gayathri0124931"},
    lifespan=lifespan,
)


def get_db():
    with get_sessions()() as db:
        yield db


DB = Annotated[Session, Depends(get_db)]


class ResearchRequest(BaseModel):
    question: str = Field(max_length=600)
    use_web: bool = True
    document_ids: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("question")
    @classmethod
    def _long_enough(cls, value: str) -> str:
        value = " ".join(value.replace("\x00", "").split())
        if len(value) < 10:
            raise ValueError("Please write the question as a full sentence")
        return value


@app.post("/documents", status_code=status.HTTP_201_CREATED)
def upload(file: UploadFile, db: DB) -> dict[str, Any]:
    name = (file.filename or "document").replace("\\", "/").rsplit("/", 1)[-1][:200]
    try:
        text = read_document(name, file.file.read(MAX_BYTES + 1))
    except DocumentError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    document = UploadedDocument(name=name, text=text)
    db.add(document)
    db.commit()
    limit = get_settings().max_source_chars
    return {"id": document.id, "name": name, "shortened": len(text) > limit}


@app.post("/research", status_code=status.HTTP_202_ACCEPTED)
def start_research(body: ResearchRequest, db: DB) -> dict[str, str]:
    if body.use_web and not jobs.web_search_available():
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Web search is not set up. Add TAVILY_API_KEY to .env, or upload a document and search only in it.",
        )
    if not body.use_web and not body.document_ids:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Turn on web search or upload at least one document")
    known = db.scalar(select(func.count()).where(UploadedDocument.id.in_(body.document_ids)))
    if known != len(set(body.document_ids)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "A document was not found. Please upload it again.")
    try:
        return {"id": jobs.start(body.question, body.use_web, body.document_ids)}
    except jobs.TooBusy:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many reports are waiting. Please try again later."
        ) from None


def _find(db: Session, run_id: str) -> ResearchRun:
    run = db.get(ResearchRun, run_id)
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    return run


@app.get("/research")
def list_research(db: DB) -> list[dict[str, Any]]:
    rows = db.execute(
        select(ResearchRun.id, ResearchRun.question, ResearchRun.status)
        .order_by(ResearchRun.created_at.desc())
        .limit(50)
    )
    return [{"id": i, "question": q, "status": s} for i, q, s in rows]


@app.get("/research/{run_id}")
def get_research(run_id: str, db: DB) -> dict[str, Any]:
    run = _find(db, run_id)
    return {
        "id": run.id,
        "question": run.question,
        "status": run.status,
        "error": run.error,
        "events": [{"id": e.id, "agent": e.agent, "message": e.message} for e in run.events],
        "outcome": run.outcome,
    }


@app.get("/research/{run_id}/report.docx")
def download(run_id: str, db: DB) -> Response:
    run = _find(db, run_id)
    if run.status != Status.DONE:
        raise HTTPException(status.HTTP_409_CONFLICT, "The report is not finished")
    outcome = Outcome.model_validate(run.outcome)
    name = re.sub(r"[^A-Za-z0-9]+", "-", outcome.report.title).strip("-")[:60] or "report"
    return Response(
        to_docx(outcome),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{name}.docx"'},
    )


@app.get("/benchmarks")
def benchmarks() -> list[dict[str, Any]]:
    files = sorted(f for f in (ROOT / "reports").glob("*.json") if not f.stem.endswith("-dev"))
    return [{"name": f.stem, **json.loads(f.read_text("utf-8"))["summary"]} for f in files]


@app.get("/health")
def health(db: DB) -> dict[str, Any]:
    db.scalar(select(1))
    settings = get_settings()
    return {
        "status": "ok",
        "model": settings.gemini_model if settings.provider == "gemini" else "extractive-baseline",
        "web_search": jobs.web_search_available(),
        "embedder": get_embedder().name,
        "checker": get_verifier().name,
    }
