# ResearchPilot AI

[![CI](https://github.com/Gayathri0124931/ResearchPilot_Ai/actions/workflows/ci.yml/badge.svg)](https://github.com/Gayathri0124931/ResearchPilot_Ai/actions/workflows/ci.yml)

ResearchPilot AI takes a research question, splits it into tasks for several AI agents, and writes a report with citations. It searches the web and your own documents, and it checks each claim against its source before the claim goes into the report.

![A report with numbered citations and the exact words they rest on](docs/report.png)

## What it does

A question becomes 1 to 4 independent research tasks. Each task gets its own researcher, and they all work in parallel, searching the web through Tavily and any PDF, Word or text files you upload.

A separate NLI model, which runs on the CPU, then decides whether a source really supports each claim. Claims without support stay out of the report. When two sources contradict each other, the report shows both versions. Tasks that the sources don't answer are listed as not answered.

You can download the report as a Word file with the references and a list of all checked claims.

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

The reasons behind this design are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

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

Both keys are free: [Gemini](https://aistudio.google.com/apikey) and [Tavily](https://app.tavily.com). Without a Gemini key, the report is written by a baseline that copies sentences from the sources. Without a Tavily key, you can still research your own documents.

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

The benchmark asks 50 questions about 25 articles on an invented country. Every right answer is known, and no model can answer from memory. The table compares two systems: the extractive baseline, which copies the closest sentences and doesn't use an LLM, and the full system running on Gemini 3.5 Flash-Lite. Live web search (Tavily) has not been measured yet, because the benchmark uses the fixed local articles.

| Metric | Baseline | Gemini |
|---|---|---|
| Questions answered completely | 56.8% (25 of 44) | 50.0% (22 of 44) |
| Required facts found | 70.1% (61 of 87) | 63.2% (55 of 87) |
| Citation precision | 100% (95 of 95) | 97.2% (106 of 109) |
| Conflicts between sources pointed out | 4 of 6 | 4 of 6 |
| Reported conflicts that are real | 9 of 9 | 7 of 8 |
| Unanswerable questions left open | 1 of 6 | 6 of 6 |
| Research tasks completed | 90.0% (54 of 60) | 67.1% (47 of 70) |
| Publishers cited per report | 2.3 | 1.0 |
| Seconds per report | 1.4 | 19.5 |
| Model cost per report | $0 | $0.00235 |

On this benchmark the simple baseline scored higher than Gemini on most measures. Gemini's clearest advantage is on the questions with no answer in the articles: it left all six open, where the baseline answered five of them. Gemini also reported one conflict that isn't in the sources, and it finished fewer research tasks. These results come from one run of each system, so the gaps should be read with the confidence intervals in the full report.

The fact checker on 50 hand-labelled claims:

| Checker | Accuracy | Accepted claims that are true |
|---|---|---|
| Word overlap | 70% | 71% (12 of 17) |
| NLI model (used here) | 92% | 100% (18 of 18) |

Comparing words lets wrong claims through when they use the right words, such as "High cost is the greatest barrier". On these 50 claims the NLI model accepted no wrong claim, but it dropped 4 of the 22 true ones.

The baseline's citations are always correct because it only copies sentences. It struggles when an answer has to be combined from several articles, where it gets a third of the questions right. It also answers 5 of the 6 questions that have no answer.

Every mistake is listed in the full report in [reports/](reports/).

To run it yourself:

```bash
python -m backend.evaluation.benchmark                                # baseline
python -m backend.evaluation.benchmark --provider gemini --delay 20   # needs GEMINI_API_KEY
```

You can also run it on GitHub: add the key as a repository secret named `GEMINI_API_KEY`, then start the Benchmark workflow in the Actions tab. It commits the report to `reports/`.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests cover invented quotes, twisted claims, conflicting sources, failed searches, limits, uploads and the benchmark's arithmetic. The Gemini and Tavily code runs against local stand-ins.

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

Atmakuri Sai Gayathri ([@Gayathri0124931](https://github.com/Gayathri0124931))
