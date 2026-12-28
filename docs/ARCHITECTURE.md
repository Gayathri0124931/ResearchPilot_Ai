# Architecture

## One question, step by step

| Agent | Who does the work | What happens |
|---|---|---|
| Planner | Gemini | Breaks the question into 1 to 4 independent tasks, each with a search query and a backup query. |
| Supervisor | Code | Sends one researcher per task, in parallel. Repeats tasks without a verified answer once, with the backup query. |
| Researcher | Gemini | Searches, stores the pages in ChromaDB, reads the 8 best passages and returns facts, each with an exact quote. |
| Analyst | Gemini | Merges facts that say the same and marks disagreements. |
| Fact checker | NLI model and code | Tests every claim against its source, then against the other sources. |
| Writer | Gemini and code | Writes from the checked claims only. Every sentence is checked once more. |

The graph is in `backend/workflows/research_graph.py`. A normal report needs about 4 to 8 model calls.

## Design decisions

### The fact checker

Claims are checked by a small natural language inference (NLI) model, `nli-deberta-v3-small`, which runs on the CPU. Its only job is to say whether a text supports a statement. Gemini writes the claims, and a second model is unlikely to make the same mistakes. Checking a claim also costs nothing.

Invented content has to get past three checks:

1. A researcher must copy a quote. If the source does not contain it word for word, the fact is dropped.
2. The claim must follow from the passage around the quote. Numbers are compared by code, because NLI models tend to overlook a wrong figure.
3. Each sentence of the report must follow from the claims it cites. If it says more, the claims themselves replace it.

### Sources that nobody cited

For every claim, the checker also looks up the closest passages in the other sources. If one of them confirms the claim, it becomes a second citation. If one contradicts it, the report shows both versions side by side.

### The supervisor

The supervisor is plain Python, because rules are enough to decide who works next. They also guarantee that a run ends, and they cap its time and cost.

### Separate tasks

A researcher sees only its own task. Prompts stay short, and the researchers can work in parallel.

### Text from the web

Tavily returns the text of each page, so the app never opens a page itself. A search result can't make the server call an internal address, and only `http` and `https` links reach a report. The text is still untrusted. The prompts say so, and a page that tricks the model still has to get past the three checks above.

### Errors

If Gemini or Tavily fails, the run stops and says why. The baseline could take over, but its report would look like a real one.

## The benchmark

Questions about the real world are hard to use as a test, because answers change and a model may know them from training. The 25 articles here are short and describe an invented country, so every right answer is known and none can come from memory.

- `datasets/benchmark.jsonl` has the 50 questions. Some need one fact and some need several articles. Six touch a point on which two articles contradict each other, and six cannot be answered.
- `datasets/facts.json` is the answer key, with the articles that state each fact. Citation precision is measured with this key, because the fact checker would only confirm its own opinion.
- `datasets/claims.jsonl` has 50 hand-labelled claims that measure the fact checker.
- The `*_dev.jsonl` files are separate examples for choosing settings.

## Known limits

- The benchmark articles are short, clear and written for this project. Real web pages are messier, so expect lower scores there. Live web search has no answer key and is not measured.
- After the first baseline run on the 50 questions, two things were changed: how reported conflicts are scored, and the rule that a conflict must lie in one sentence. The conflict results may be slightly optimistic because of this.
- The fact checker is strict. It drops some true claims, mostly when the wording is far from the source.
- A source can be wrong. The checker only tells you whether the source says something.
- There are no user accounts. Run it on your own computer or behind a password.
- RAGAS and DeepEval are not used. Both ask a language model to judge the answers, which would use up a free Gemini quota. The benchmark has an answer key, so it doesn't need them.
