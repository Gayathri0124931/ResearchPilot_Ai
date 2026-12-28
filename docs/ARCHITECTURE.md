# How it works, and why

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

**The model that writes does not check itself.** The fact checker uses a small natural language inference (NLI) model, `nli-deberta-v3-small`, which runs on the CPU. It was trained for exactly one job: does this text support that statement? It does not share Gemini's mistakes, and it costs nothing per claim.

**Three nets catch invented content.**
1. A researcher must copy a quote. If the source does not contain it word for word, the fact is dropped.
2. The claim must follow from the passage around the quote. Numbers are compared by code, because NLI models tend to overlook a wrong figure.
3. Each sentence of the report must follow from the claims it cites. If it says more, the claims themselves replace it.

**A claim is also tested against sources that nobody cited.** For every claim, the closest passages from the other sources are searched. If one confirms it, it becomes a second source. If one contradicts it, the report shows both versions side by side instead of silently choosing one.

**The supervisor is code.** Deciding who works next needs no intelligence here, only rules. Code cannot loop forever, and it gives every run an upper limit on time and cost.

**Researchers see only their own task.** That keeps prompts short and lets them work in parallel.

**The app never opens web pages itself.** Tavily returns the text. A search result therefore cannot make the server call an internal address, and only `http` and `https` links reach a report. Text from the web is still untrusted: prompts say so, and a page that tricks the model still has to pass the three nets.

**Errors are shown, not hidden.** If Gemini or Tavily fails, the run stops and says why. A report from a weaker fallback would look like a real one.

## The benchmark

Questions about the real world make poor tests: answers change, and a model may know them from training. This benchmark uses 25 short articles about an invented country, so every right answer is known and none can come from memory.

- `datasets/benchmark.jsonl`: 50 questions. Some need one fact, some need several articles, six touch a point on which two articles contradict each other, and six cannot be answered.
- `datasets/facts.json`: the answer key, with the articles that state each fact. Citation precision uses this key and not the fact checker, which would only confirm its own opinion.
- `datasets/claims.jsonl`: 50 hand-labelled claims that measure the fact checker itself.
- `*_dev.jsonl`: separate examples for choosing settings.

## Known limits

- The benchmark articles are short, clear and written for this project. Real web pages are messier, so expect lower scores there. Live web search has no answer key and is not measured.
- After the first baseline run on the 50 questions, two things were changed: how reported conflicts are scored, and the rule that a conflict must lie in one sentence. The conflict results may therefore be slightly optimistic.
- The fact checker is strict. It drops some true claims, mostly when the wording is far from the source.
- It checks whether a source says something, not whether the source is right.
- There are no user accounts. Run it on your own computer or behind a password.
- RAGAS and DeepEval are not used. Both ask a language model to judge the answers, which would use up a free Gemini quota. The benchmark has an answer key instead.
