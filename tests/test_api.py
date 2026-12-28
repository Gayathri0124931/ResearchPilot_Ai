"""The HTTP API and background runs."""

import io
import time

import docx
import pytest
from fastapi.testclient import TestClient

from backend.database.models import ResearchRun, Status
from backend.database.session import Base, get_sessions
from backend.main import app
from backend.services import jobs

TEXT = "Voltari sold 76,000 scooters in 2024. The Voltari factory in Henna Valley employs 2,300 people."


@pytest.fixture
def client():
    with get_sessions()() as db:
        Base.metadata.drop_all(db.get_bind())
    with TestClient(app) as client:
        yield client


def upload(client, name="notes.txt", data=None):
    data = data or TEXT.encode()
    return client.post("/documents", files={"file": (name, data)})


def finish(client, run_id):
    for _ in range(200):
        run = client.get(f"/research/{run_id}").json()
        if run["status"] in ("done", "failed"):
            return run
        time.sleep(0.05)
    raise AssertionError("the run did not finish")


def test_report_from_an_uploaded_document(client):
    document = upload(client).json()
    body = {
        "question": "How many scooters did Voltari sell in 2024?",
        "use_web": False,
        "document_ids": [document["id"]],
    }
    started = client.post("/research", json=body)
    assert started.status_code == 202
    run = finish(client, started.json()["id"])
    assert run["status"] == "done", run["error"]
    report = run["outcome"]["report"]
    assert "76,000" in report["sections"][0]["sentences"][0]["text"]
    assert {e["agent"] for e in run["events"]} >= {
        "Planner",
        "Supervisor",
        "Researcher",
        "Fact checker",
        "Writer",
    }
    assert client.get("/research").json()[0]["id"] == run["id"]

    file = client.get(f"/research/{run['id']}/report.docx")
    text = "\n".join(p.text for p in docx.Document(io.BytesIO(file.content)).paragraphs)
    assert "76,000" in text and "[1] Your document. notes.txt." in text
    assert file.headers["content-disposition"].endswith('.docx"')


@pytest.mark.parametrize(
    ("body", "code", "words"),
    [
        ({"question": "short", "use_web": False}, 422, "full sentence"),
        ({"question": "A question without any source", "use_web": False}, 422, "upload at least one"),
        ({"question": "A question for the whole web"}, 422, "TAVILY_API_KEY"),
        (
            {"question": "A question with a lost file", "use_web": False, "document_ids": ["x"]},
            404,
            "upload it again",
        ),
    ],
)
def test_requests_that_cannot_work_are_explained(client, body, code, words):
    response = client.post("/research", json=body)
    assert response.status_code == code
    assert words in response.text


def test_bad_uploads_and_unknown_reports(client):
    assert upload(client, "a.exe").status_code == 422
    assert upload(client, "../../etc/x.txt").json()["name"] == "x.txt"
    assert client.get("/research/unknown").status_code == 404


def test_unexpected_errors_are_not_shown_to_the_user(client, monkeypatch):
    def explode(*args, **kwargs):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(jobs, "run_research", explode)
    document = upload(client).json()["id"]
    body = {"question": "What does the document say?", "use_web": False, "document_ids": [document]}
    run = finish(client, client.post("/research", json=body).json()["id"])
    assert run["status"] == "failed" and "secret" not in run["error"]
    assert client.get(f"/research/{run['id']}/report.docx").status_code == 409


def test_waiting_runs_are_limited_and_closed_after_a_restart(client):
    with get_sessions()() as db:
        db.add_all(ResearchRun(question="q", use_web=False, document_ids=[]) for _ in range(jobs.MAX_WAITING))
        db.commit()
    document = upload(client).json()["id"]
    body = {"question": "What does the document say?", "use_web": False, "document_ids": [document]}
    assert client.post("/research", json=body).status_code == 429
    jobs.close_interrupted_runs()
    with get_sessions()() as db:
        assert {r.status for r in db.query(ResearchRun)} == {Status.FAILED}
    assert client.post("/research", json=body).status_code == 202
