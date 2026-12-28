"""Measure the research team on questions with known answers.

    python -m backend.evaluation.benchmark                     # extractive baseline
    python -m backend.evaluation.benchmark --provider gemini   # needs GEMINI_API_KEY

The benchmark searches a fixed collection of 25 invented articles about an invented
country instead of the web. Every right answer is therefore known, no model can answer
from memory, and a run can be repeated.

If the API limit is reached, the run stops and keeps what it has. Continue later with
`--resume reports/gemini.json`.
"""

import argparse
import json
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from backend.config import ROOT
from backend.evaluation import metrics as m
from backend.llm.base import LLMError
from backend.services.embeddings import Embedder, get_embedder
from backend.services.verifier import SimpleVerifier, Verifier, get_verifier
from backend.tools.web_search import CorpusSearch
from backend.workflows.research_graph import make_brain, run_research

DATA = ROOT / "datasets"
KINDS = ["single", "several", "combine", "conflict", "unanswerable"]


def load(name: str) -> list[dict]:
    return [json.loads(line) for line in (DATA / f"{name}.jsonl").read_text("utf-8").splitlines()]


def load_facts() -> dict:
    return json.loads((DATA / "facts.json").read_text("utf-8"))


def load_conflicts() -> list[list[str]]:
    """The four points on which articles of the collection contradict each other."""
    return json.loads((DATA / "conflicts.json").read_text("utf-8"))


def ask(row: dict, provider: str, search: CorpusSearch, embedder: Embedder, verifier: Verifier) -> dict:
    outcome = run_research(
        row["question"],
        search=search,
        brain=make_brain(provider, embedder),
        embedder=embedder,
        verifier=verifier,
    )
    report, facts = outcome.report, load_facts()
    statements = m.report_statements(report)
    return {
        "id": row["id"],
        "type": row["type"],
        "question": row["question"],
        "wanted": row["facts"],
        "found": m.found_facts(statements, row["facts"], facts),
        "citations": m.judge_citations(statements, row["facts"], facts),
        "statements": statements,
        "disputed": [
            {
                "statement": d.statement,
                "against": d.against,
                "real": m.is_real_conflict((d.statement, d.against), load_conflicts(), facts),
            }
            for d in report.disputed
        ],
        "publishers": sorted({r.source.publisher for r in report.references}),
        "tasks": len(outcome.plan.tasks),
        "tasks_answered": len(outcome.plan.tasks) - len(report.unanswered),
        "rounds": outcome.rounds,
        "claims": {v: sum(c.verdict == v for c in outcome.claims) for v in ("supported", "disputed", "unsupported")},
        "quotes_rejected": outcome.quotes_rejected,
        "sentences_replaced": outcome.sentences_replaced,
        "llm_calls": outcome.usage.llm_calls,
        "tokens_in": outcome.usage.tokens_in,
        "tokens_out": outcome.usage.tokens_out,
        "cost_usd": outcome.cost_usd,
        "seconds": outcome.seconds,
    }


def run(rows: list[dict], finished: dict[str, dict], delay: float, ask_one) -> tuple[list[dict], str | None]:
    """Returns the results so far, and the reason if the run had to stop early."""
    results, asked = [], 0
    for number, row in enumerate(rows, start=1):
        earlier = finished.get(row["id"])
        if earlier and earlier["question"] == row["question"]:
            results.append(earlier)
            continue
        if asked and delay:
            time.sleep(delay)
        asked += 1
        try:
            results.append(ask_one(row))
        except LLMError as error:
            return results, str(error)
        if number % 10 == 0 or number == len(rows):
            print(f"{number}/{len(rows)} questions done", file=sys.stderr)
    return results, None


def check_verifier(verifier: Verifier, split: str) -> dict:
    """How good is the fact checker itself, on claims that were labelled by hand?"""
    texts = {p.stem: p.read_text("utf-8").split("\n---\n", 1)[1] for p in (DATA / "corpus").glob("*.md")}
    rows = load(split)
    names = {"supports": "supported", "contradicts": "contradicted", "neutral": "not_stated"}
    said = [names[j.label] for j in verifier.judge([(r["claim"], texts[r["document"]]) for r in rows])]
    accepted = [r["label"] == "supported" for r, s in zip(rows, said, strict=True) if s == "supported"]
    true = [s == "supported" for r, s in zip(rows, said, strict=True) if r["label"] == "supported"]
    return {
        "name": verifier.name,
        "accuracy": m.ratio(
            [(s == "supported") == (r["label"] == "supported") for r, s in zip(rows, said, strict=True)]
        ),
        "accepted_claims_that_are_true": m.ratio(accepted),
        "true_claims_accepted": m.ratio(true),
        "exact_label": m.ratio([s == r["label"] for r, s in zip(rows, said, strict=True)]),
        "mistakes": [
            {**r, "said": s}
            for r, s in zip(rows, said, strict=True)
            if (s == "supported") != (r["label"] == "supported")
        ],
    }


def summarise(results: list[dict], planned: int, stopped: str | None, model: str) -> dict:
    facts = load_facts()
    answerable = [r for r in results if r["wanted"]]
    unanswerable = [r for r in results if not r["wanted"]]
    several = [r for r in answerable if len({tuple(facts[f]["documents"]) for f in r["wanted"]}) > 1]
    conflicts = [r for r in results if r["type"] == "conflict"]
    costs = [r["cost_usd"] for r in results]
    seconds = [r["seconds"] for r in results]
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "model": model,
        "questions": len(results),
        "missing": planned - len(results),
        "stopped": stopped,
        "complete_answers": m.ratio([len(r["found"]) == len(r["wanted"]) for r in answerable]),
        "facts_found": m.ratio([f in r["found"] for r in answerable for f in r["wanted"]]),
        "by_type": {
            kind: m.ratio(
                [len(r["found"]) == len(r["wanted"]) and (bool(r["wanted"]) or not r["statements"])
                 for r in results if r["type"] == kind]
            )
            for kind in KINDS
        },
        "citation_precision": m.ratio([c for r in results for c in r["citations"]]),
        "unanswerable_left_open": m.ratio([not r["statements"] for r in unanswerable]),
        "conflicts_flagged": m.ratio([any(d["real"] for d in r["disputed"]) for r in conflicts]),
        "disputes_real": m.ratio([d["real"] for r in results for d in r["disputed"]]),
        "task_completion": m.ratio(
            [i < r["tasks_answered"] for r in answerable for i in range(r["tasks"])]
        ),
        "publishers_per_report": statistics.mean(len(r["publishers"]) for r in answerable)
        if answerable
        else None,
        "several_sources_used": m.ratio([len(r["publishers"]) > 1 for r in several]),
        "quotes_rejected": sum(r["quotes_rejected"] for r in results),
        "claims_rejected": sum(r["claims"]["unsupported"] for r in results),
        "claims_total": sum(sum(r["claims"].values()) for r in results),
        "sentences_replaced": sum(r["sentences_replaced"] for r in results),
        "seconds": {
            "mean": statistics.mean(seconds),
            "p50": m.percentile(seconds, 50),
            "p95": m.percentile(seconds, 95),
        },
        "llm_calls_per_report": statistics.mean(r["llm_calls"] for r in results),
        "cost_per_report_usd": statistics.mean(costs) if None not in costs else None,
    }  # fmt: skip


def share(p: dict) -> str:
    if p["value"] is None:
        return "n/a"
    return f"{p['value'] * 100:.1f}% ({p['good']}/{p['total']}, 95% CI {p['low'] * 100:.0f} to {p['high'] * 100:.0f}%)"


def to_markdown(s: dict, results: list[dict]) -> str:
    baseline = s["model"] == "extractive-baseline"
    cost = s["cost_per_report_usd"]
    lines = [
        f"# Benchmark: {s['model']}",
        "",
        f"{s['questions']} questions on {s['generated_at'][:10]}. Search used `{s['embedder']}`, and the "
        f"fact checker used `{s['checker']['name']}`.",
        "",
    ]
    if baseline:
        lines += [
            "This is the **extractive baseline**. It copies the closest sentences from the sources and "
            "is not a language model.",
            "",
        ]
    if s["missing"]:
        lines += [
            f"> **Not complete, so do not quote it.** {s['missing']} questions are missing. "
            f"{s['stopped'] or ''}. Continue with `--resume`.",
            "",
        ]
    lines += [
        "| Metric | Result |",
        "|---|---|",
        f"| Questions answered completely | {share(s['complete_answers'])} |",
        f"| Required facts found | {share(s['facts_found'])} |",
        f"| Citation precision | {share(s['citation_precision'])} |",
        f"| Unanswerable questions left open | {share(s['unanswerable_left_open'])} |",
        f"| Conflicts between sources pointed out | {share(s['conflicts_flagged'])} |",
        f"| Reported conflicts that are real | {share(s['disputes_real'])} |",
        f"| Research tasks completed | {share(s['task_completion'])} |",
        f"| Publishers cited per report | {s['publishers_per_report'] or 0:.1f} |",
        f"| Several publishers cited where the answer needs them | {share(s['several_sources_used'])} |",
        f"| Claims rejected by the fact checker | {s['claims_rejected']} of {s['claims_total']} |",
        f"| Quotes rejected because the source does not contain them | {s['quotes_rejected']} |",
        f"| Sentences replaced or removed by the final check | {s['sentences_replaced']} |",
        f"| Seconds per report, mean / p50 / p95 | {s['seconds']['mean']:.1f} / {s['seconds']['p50']:.1f} / "
        f"{s['seconds']['p95']:.1f} |",
        f"| Model calls per report | {s['llm_calls_per_report']:.1f} |",
        f"| Model cost per report | {'not known' if cost is None else f'${cost:.5f}'} |",
        "",
        "## Complete answers by type of question",
        "",
        "| Type | Result |",
        "|---|---|",
        *[f"| {kind} | {share(p)} |" for kind, p in s["by_type"].items()],
        "",
        "## The fact checker on hand-labelled claims",
        "",
        "| Checker | Accuracy | Accepted claims that are true | True claims accepted |",
        "|---|---|---|---|",
    ]
    for c in {c["name"]: c for c in (s["checker"], s["word_overlap_checker"])}.values():
        lines.append(
            f"| `{c['name']}` | {share(c['accuracy'])} | {share(c['accepted_claims_that_are_true'])} | "
            f"{share(c['true_claims_accepted'])} |"
        )
    lines += ["", f"Mistakes of `{s['checker']['name']}`:", ""]
    lines += [f"- {x['id']} ({x['label']}, judged {x['said']}): {x['claim']}" for x in s["checker"]["mistakes"]] or [
        "None."
    ]
    lines += ["", "## Questions with a problem", "", "| ID | Question | Problem |", "|---|---|---|"]
    for r in results:
        missing = [f for f in r["wanted"] if f not in r["found"]]
        problems = [f"missing: {', '.join(missing)}"] if missing else []
        if not r["wanted"] and r["statements"]:
            problems.append("answered, but the sources do not say")
        if not all(r["citations"]):
            problems.append(f"{r['citations'].count(False)} wrong citations")
        if r["type"] == "conflict" and not any(d["real"] for d in r["disputed"]):
            problems.append("conflict not pointed out")
        problems += [
            f'reports a conflict that does not exist: "{d["statement"]}" against "{d["against"]}"'
            for d in r["disputed"]
            if not d["real"]
        ]
        if problems:
            lines.append(f"| {r['id']} | {r['question']} | {'; '.join(problems)} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--provider", choices=["baseline", "gemini"], default="baseline")
    parser.add_argument("--split", choices=["test", "dev"], default="test")
    parser.add_argument("--delay", type=float, default=0, help="seconds between questions")
    parser.add_argument("--resume", metavar="FILE", help="JSON report of an unfinished run")
    parser.add_argument("--name", help="report file name (default: the provider)")
    args = parser.parse_args()

    embedder, verifier = get_embedder(), get_verifier()
    search = CorpusSearch(DATA / "corpus", embedder)
    model = make_brain(args.provider, embedder).model
    dev = "_dev" if args.split == "dev" else ""
    rows = load(f"benchmark{dev}")
    finished = {}
    if args.resume:
        earlier = json.loads(Path(args.resume).read_text("utf-8"))
        if earlier["summary"]["model"] != model:
            raise SystemExit(f"{args.resume} is a report for {earlier['summary']['model']}, not {model}")
        finished = {r["id"]: r for r in earlier["results"]}
        print(f"Reusing {len(finished)} finished questions", file=sys.stderr)

    results, stopped = run(rows, finished, args.delay, lambda row: ask(row, args.provider, search, embedder, verifier))
    if not results:
        print(f"No question was answered. {stopped}", file=sys.stderr)
        return 1
    summary = summarise(results, len(rows), stopped, model)
    summary["embedder"] = embedder.name
    summary["checker"] = check_verifier(verifier, f"claims{dev}")
    summary["word_overlap_checker"] = check_verifier(SimpleVerifier(), f"claims{dev}")

    name = args.name or args.provider + dev.replace("_", "-")
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    data = {"summary": summary, "results": results}
    (folder / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    markdown = to_markdown(summary, results)
    (folder / f"{name}.md").write_text(markdown, "utf-8")
    print(markdown)
    if stopped:
        print(f"Stopped early. {stopped}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
