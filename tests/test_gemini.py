"""The Gemini prompts against a local stand-in for the API.

This checks what is sent and how answers are read. It says nothing about how good the
answers of the real model are: the benchmark measures that.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from pydantic import SecretStr

from backend.config import get_settings
from backend.llm import gemini
from backend.llm.base import LLMError
from backend.workflows.research_graph import run_research

QUOTE = "The desalination plant was built by Aquenta and cost 410 million tarins."


@pytest.fixture
def api(monkeypatch):
    """Answers each agent by the role named in its instructions, and records the requests."""
    answers, requests = {}, []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(request)
            role = request["systemInstruction"]["parts"][0]["text"]
            name = next(n for n in ("planner", "researcher", "analyst", "write the final") if n in role[:60])
            answer = answers[name]
            if isinstance(answer, list):
                answer = answer.pop(0)
            if isinstance(answer, int):
                status, body = answer, {"error": {"code": answer, "message": "no", "status": "ERROR"}}
            else:
                content = {"role": "model", "parts": [{"text": json.dumps(answer)}]}
                usage = {"promptTokenCount": 100, "candidatesTokenCount": 10, "thoughtsTokenCount": 10}
                status, body = 200, {"candidates": [{"content": content}], "usageMetadata": usage}
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(get_settings(), "gemini_api_key", SecretStr("test"))
    monkeypatch.setattr(get_settings(), "gemini_base_url", f"http://127.0.0.1:{server.server_port}")
    gemini._client.cache_clear()
    answers.update(
        planner={"title": "The plant", "tasks": [
            {"question": "Who built the desalination plant in Port Calden and what did it cost?",
             "query": "Port Calden desalination plant builder cost", "backup_query": "Aquenta plant price"}]},
        researcher=lambda: None,
        analyst={"claims": [{"text": QUOTE, "finding_ids": ["F1"]}], "disagreements": []},
    )  # fmt: skip
    answers["write the final"] = {
        "summary": [{"text": QUOTE, "claim_ids": ["C1"]}],
        "sections": [{"heading": "Cost", "sentences": [{"text": QUOTE, "claim_ids": ["C1"]}]}],
        "table": None,
    }
    yield answers, requests
    server.shutdown()
    gemini._client.cache_clear()


def finding(corpus):
    """Source IDs depend on the search order, so find the one the plant's article gets."""
    results = corpus.search("Port Calden desalination plant builder cost")
    number = next(i for i, d in enumerate(results, 1) if QUOTE in d.text)
    return {"findings": [{"claim": QUOTE, "source_id": f"S{number}", "quote": QUOTE}]}


def test_all_agents_work_together(api, corpus):
    answers, requests = api
    answers["researcher"] = finding(corpus)
    outcome = run_research("Who built the plant?", search=corpus, brain=gemini.GeminiBrain())
    assert outcome.report.summary[0].text == QUOTE
    assert outcome.usage.llm_calls == 4
    assert (outcome.usage.tokens_in, outcome.usage.tokens_out) == (400, 80)
    assert outcome.cost_usd == pytest.approx((400 * 0.30 + 80 * 2.50) / 1e6)
    for request in requests:
        assert request["generationConfig"]["responseMimeType"] == "application/json"
        assert request["generationConfig"]["responseJsonSchema"]["type"] == "object"
    sent = json.loads(requests[1]["contents"][0]["parts"][0]["text"])
    assert sent["task"].startswith("Who built the desalination plant")
    assert "Who built the plant?" not in json.dumps(sent)  # researchers see only their own task


def test_an_invalid_answer_is_asked_again_once(api, corpus):
    answers, requests = api
    answers["researcher"] = finding(corpus)
    answers["planner"] = [{"title": "x", "tasks": []}, answers["planner"]]
    run_research("Who built the plant?", search=corpus, brain=gemini.GeminiBrain())
    assert "was not valid" in requests[1]["contents"][0]["parts"][0]["text"]


def test_errors_are_explained(api, corpus):
    answers, _ = api
    answers["planner"] = 403
    with pytest.raises(LLMError, match="error 403"):
        run_research("Who built the plant?", search=corpus, brain=gemini.GeminiBrain())
