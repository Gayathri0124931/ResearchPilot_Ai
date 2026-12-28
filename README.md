# ResearchPilot AI

[![CI](https://github.com/Gayathri0124931/ResearchPilot_Ai/actions/workflows/ci.yml/badge.svg)](https://github.com/Gayathri0124931/ResearchPilot_Ai/actions/workflows/ci.yml)

A team of AI agents that researches a question and writes a report in which every sentence has been checked against its source. It splits the question into tasks, searches the web and your own documents in parallel, verifies each claim, and shows where sources disagree.

![A report with numbered citations and the exact words they rest on](docs/report.png)

## What it does

- **Plans the work.** A question becomes 1 to 4 independent research tasks.
- **Researches in parallel.** One researcher per task searches the web (Tavily) and your PDF, Word and text files.
- **Checks facts with a separate model.** An NLI model on the CPU decides whether a source really supports a claim. Unsupported claims stay out of the report.
- **Shows disagreement.** If sources contradict each other, the report gives both versions.
- **Admits gaps.** Questions that the sources do not answer are listed as not answered.
- **Exports to Word**, with references and a list of all checked claims.

## Architecture

```mermaid
flowchart LR
    Q[Question] --> P[Planner]
    P --> S{Supervisor}
    S --> R1[Researcher]
    S --> R2[Researcher]
    S --> R3[Researcher]
    R1 & R2 & R3 --> A[Analyst]
    A --> F[Fact checker]
    F -->|no verified answer yet| S
    S -->|all done| W[Writer]
    W --> O[Report with citations]
    R1 & R2 & R3 -.-> T[(Tavily search)]
    R1 & R2 & R3 -.-> C[(ChromaDB)]
    F -.-> C
```

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains the design decisions.

| Part | Technology |
|---|---|
| Agents | LangGraph, Gemini API with structured output, Pydantic |
| Search | Tavily, ChromaDB, Sentence Transformers (all-MiniLM-L6-v2) |
| Fact checking | NLI cross-encoder (nli-deberta-v3-small) and number checks |
| Backend | Python, FastAPI, SQLAlchemy, PostgreSQL, python-docx |
| Frontend | Next.js, React, TypeScript |
| Delivery | Docker Compose, GitHub Actions, AWS EC2 guide |

## Run it

You need Docker.

```bash
git clone https://github.com/Gayathri0124931/ResearchPilot_Ai.git
cd ResearchPilot_Ai
cp .env.example .env    # then add your keys and a database password
docker compose up --build
```

Open http://localhost:3000. The API documentation is at http://localhost:8000/docs.

Both keys are free: [Gemini](https://aistudio.google.com/apikey) and [Tavily](https://app.tavily.com). Without a Gemini key, a baseline that only copies sentences writes the report. Without a Tavily key, you can research in your own documents.

<details>
<summary>Run it without Docker</summary>

You need Python 3.12 or newer and Node.js 22. The backend uses SQLite unless `DATABASE_URL` is set.

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app

# in a second terminal
cd frontend
npm install
npm run dev
```

</details>

To put it online, see [docs/DEPLOY_AWS.md](docs/DEPLOY_AWS.md).

## Benchmark

50 questions over a fixed collection of 25 articles about an invented country, so every right answer is known and no model can answer from memory. These are the results of the **extractive baseline**, which copies the closest sentences and is not a language model. Gemini has not been measured yet, and neither has live web search.

| Metric | Baseline |
|---|---|
| Questions answered completely | 56.8% (25 of 44, 95% CI 42 to 70%) |
| Required facts found | 70.1% (61 of 87) |
| Citation precision | 100% (95 of 95) |
| Conflicts between sources pointed out | 4 of 6 |
| Reported conflicts that are real | 9 of 9 |
| Unanswerable questions left open | 1 of 6 |
| Research tasks completed | 90.0% (54 of 60) |
| Publishers cited per report | 2.3 |
| Seconds per report | 1.4 |

The fact checker on 50 hand-labelled claims:

| Checker | Accuracy | Accepted claims that are true |
|---|---|---|
| Word overlap | 70% | 71% (12 of 17) |
| **NLI model (used here)** | **92%** | **100% (18 of 18)** |

What the results say:

- **The NLI model earns its place.** Comparing words accepts wrong claims that use the right words, such as "High cost is the greatest barrier". On these 50 claims, the NLI model accepted no wrong claim, but it dropped 4 of 22 true ones.
- **Copying sentences is not research.** The baseline cites correctly, because it only copies. It answers a third of the questions that combine several articles, and it answers 5 of 6 questions that have no answer. This is where a language model should help.

The full report, with every mistake, is in [reports/](reports/).

Run it yourself:

```bash
python -m backend.evaluation.benchmark                                # baseline
python -m backend.evaluation.benchmark --provider gemini --delay 20   # needs GEMINI_API_KEY
```

You can also run it on GitHub: add the key as a repository secret named `GEMINI_API_KEY`, then start the **Benchmark** workflow in the Actions tab. It commits the report to `reports/`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests cover invented quotes, twisted claims, conflicting sources, failed searches, limits, uploads and the benchmark's arithmetic. The Gemini and Tavily code is tested against local stand-ins.

## Project structure

```
backend/
  agents/        planner, researcher, analyst, fact checker, writer
  workflows/     the LangGraph graph with the supervisor
  tools/         web search, document reader, text helpers
  services/      ChromaDB library, embeddings, NLI model, jobs, Word export
  llm/           Gemini prompts and the baseline
  evaluation/    benchmark and metrics
  database/      tables
frontend/        Next.js app
datasets/        25 invented articles, questions, answer key, labelled claims
reports/         measured results
tests/
docs/
```

## Author

**Atmakuri Sai Gayathri** ([@Gayathri0124931](https://github.com/Gayathri0124931))
