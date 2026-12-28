---
name: LangGraph research agent
overview: Durvankur types each file. The assistant explains one step, reviews what they wrote, then gives the next step. The app searches DuckDuckGo, scores hits in code against a proof threshold, and answers only from sources that pass, using free OpenRouter models.
todos:
  - id: scaffold
    content: Durvankur creates the venv, requirements.txt, .env.example, and app package
    status: pending
  - id: state
    content: Durvankur writes ResearchState in app/state.py
    status: pending
  - id: scoring
    content: Durvankur writes proof score, tier, and corroboration, then tests them with no network
    status: pending
  - id: search-llm
    content: Durvankur writes the ddgs search wrapper and ChatOpenRouter JSON helper
    status: pending
  - id: graph
    content: Durvankur wires StateGraph nodes, the conditional route, and MemorySaver
    status: pending
  - id: cli
    content: Durvankur adds the CLI entrypoint and a short README
    status: pending
isProject: false
---

# LangGraph research agent

A learning project: one question in, a cited answer out, and a visible reason when the evidence is too weak to answer. The proof bar lives in Python. The model proposes queries, judges relevance, and writes. It cannot raise its own score.

## How we build it

Durvankur writes every file. The assistant gives one step at a time: what to create, why that piece exists, and how to check it. The assistant does not create or edit the project files. After each step, Durvankur pastes the file or says it is done, and the assistant reviews it before the next step.

Order:

1. Virtualenv, `requirements.txt`, `.env.example`, empty `app` package.
2. `app/state.py` — the shared memory of the graph.
3. `app/scoring.py` and `tests/test_scoring.py` — the proof bar, with no network.
4. `app/search.py` — DuckDuckGo hits only.
5. `app/llm.py` — OpenRouter client and JSON parsing.
6. `app/graph.py` — nodes, the router, `MemorySaver`.
7. `app/main.py` and a short README — run one question and read the trace.

## What you will learn

LangGraph is a state machine. Each node reads the shared state and returns a partial update. Edges decide which node runs next. A conditional edge is how the agent chooses “search again,” “answer,” or “refuse.”

The proof gate is a normal function, not a sentence in the prompt. Prompts get ignored. A threshold in code does not.

## Shape of one run

```mermaid
flowchart TD
    startNode[START] --> planSearch
    planSearch --> webSearch
    webSearch --> scoreEvidence
    scoreEvidence --> route{enough_proof}
    route -->|accepted_below_min_and_rounds_left| planSearch
    route -->|accepted_meets_min| writeAnswer
    route -->|rounds_exhausted| abstain
    writeAnswer --> endNode[END]
    abstain --> endNode
```

Happy path is three model calls: plan, score, write. One extra search round adds two more calls (plan and score). OpenRouter `:free` models are capped at about 20 requests per minute and 50 per day, so the graph stops after 2 rounds.

## Proof score

Each search hit becomes one evidence item: title, url, domain, snippet, and a short claim the model extracts.

`proof_score = 0.5 * relevance + 0.2 * tier + 0.3 * corroboration`

- **relevance** (0 to 1): one batched model call. Does this snippet actually bear on the question? A government page about a different topic still scores low.
- **tier** (0 to 1): code, from the domain. `.gov` and `.edu` score 1.0. Wikipedia and a short list of major news domains score 0.6. Everything else scores 0.3. This is a prior, not a verdict.
- **corroboration** (0 or 1): code, after scoring. 1 when another hit from a different domain extracted a similar claim (token overlap on the claim text). No extra model call.

A hit is **accepted** only when `proof_score >= 0.65` and `relevance >= 0.5`. Both knobs live in environment variables so you can watch the same question fail or pass as you move the bar.

**Confidence** is the mean `proof_score` of the accepted hits the answer cites. Python computes it. The model does not get to invent the number.

**Abstain** when fewer than 2 accepted hits remain after 2 rounds. The output lists the best rejected scores so you can see why.

The writer receives only the accepted list. Every factual sentence must cite one of those URLs. Rejected snippets never enter that prompt.

## Stack

- Python 3.11+, `langgraph`, `langchain-core`, `langchain-openrouter`, `ddgs`, `pydantic`, `python-dotenv`.
- Model: `ChatOpenRouter` with `OPENROUTER_MODEL` defaulting to `openrouter/free` and `temperature=0`. Key in `OPENROUTER_API_KEY`.
- Search: a short wrapper around the `ddgs` package (`DDGS().text(...)`), returning title, href, and body. `langchain-community` was sunset in 2026, so this project does not depend on `DuckDuckGoSearchRun`.
- Structured model output: ask for JSON and parse it with Pydantic. Free models often fail tool-calling. One retry on a bad JSON response, then treat that hit as relevance 0.

## Files

Flat on purpose. Six modules are enough to see the graph.

- [app/state.py](/Users/durvankur/WORK/Research_agent/app/state.py) — `Evidence` and `ResearchState` as `TypedDict`s. `trace: Annotated[list[str], operator.add]` is the only reducer, so each node can append a line you print at the end. `sources` is replaced, not appended, so a second search round does not duplicate hits.
- [app/scoring.py](/Users/durvankur/WORK/Research_agent/app/scoring.py) — domain tier, corroboration, `proof_score`, accept/reject. No network. This is the file the tests lock down.
- [app/search.py](/Users/durvankur/WORK/Research_agent/app/search.py) — DuckDuckGo text search, dedupe by URL, cap at 4 results per query and 8 unique hits per round.
- [app/llm.py](/Users/durvankur/WORK/Research_agent/app/llm.py) — one `ChatOpenRouter` factory plus a JSON helper.
- [app/graph.py](/Users/durvankur/WORK/Research_agent/app/graph.py) — nodes `plan_search`, `web_search`, `score_evidence`, `write_answer`, `abstain`, and router `route_after_score`. Compiled with `MemorySaver` so you can inspect state after a run.
- [app/main.py](/Users/durvankur/WORK/Research_agent/app/main.py) — `python -m app.main "your question"` prints the trace, accepted and rejected evidence, the answer, and the confidence.
- [tests/test_scoring.py](/Users/durvankur/WORK/Research_agent/tests/test_scoring.py) — tier, corroboration, threshold, and the router’s three outcomes, using fake evidence. No API key.
- [requirements.txt](/Users/durvankur/WORK/Research_agent/requirements.txt), [.env.example](/Users/durvankur/WORK/Research_agent/.env.example), [README.md](/Users/durvankur/WORK/Research_agent/README.md) — install, the score formula, the rate-limit budget, and one example question.

## Node contracts

- `plan_search`: question in, up to 3 queries out. On a retry, the prompt also sees which claims were rejected and asks for different queries.
- `web_search`: queries in, raw hits out. No model.
- `score_evidence`: one model call for relevance and a one-sentence claim per hit, then `scoring.py` fills tier, corroboration, and accept/reject.
- `route_after_score`: returns `plan_search`, `write_answer`, or `abstain`. It is not a node. It returns a name, not a state update.
- `write_answer` and `abstain`: final text plus confidence. Abstain’s confidence is 0.

## Out of scope for v1

Full-page fetching, embeddings, multi-agent debate, and a UI. Those hide the graph. Add a page fetch later only if snippets are too thin to score. DuckDuckGo will rate-limit or return empty results sometimes; the search node records that on the trace and the graph abstains instead of inventing sources.