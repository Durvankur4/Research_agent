# Research Agent

A work-in-progress web research tool for developers building question-answering systems: it searches the web and uses fixed, testable scoring rules to decide which sources are strong enough to use as evidence.

> **Status:** The search and evidence-scoring modules are implemented and tested. The LLM integration, LangGraph workflow and answer-writing step are planned but not yet implemented.

## Demo

<!-- TODO: add demo GIF -->
<!-- TODO: add live demo link -->
**TODO:** Add a demo GIF or short video showing a web search, the score of each result, and accepted versus rejected sources.

**Live demo:** TODO: add live link.

## Why it matters

LLM research tools can write confident answers from weak, irrelevant or duplicate sources. When the only safeguard is an instruction in a prompt, it is difficult to inspect or test why a source was trusted. This project puts that decision in Python, with explicit weights and thresholds that can be tested offline.

## Features

- **Web search:** `search_web()` queries DuckDuckGo through `ddgs` and returns four results by default. Each result stores its title, URL, snippet and normalized domain.
- **Source tiers:** `.gov` and `.edu` domains receive 1.0; `reuters.com` and `en.wikipedia.org` receive 0.6; all other domains receive 0.3.
- **Cross-domain corroboration:** Claims from different domains corroborate each other when the Jaccard similarity of their lowercased words is above 0.5. Matching claims from the same domain do not count.
- **Evidence gate:** A source is accepted only if its proof score meets the threshold (default 0.65) and its relevance is at least 0.5. Scoring returns new records and leaves the input unchanged.
- **State definition:** `Evidence` and `ResearchState` define the data for the planned LangGraph workflow.
- **Offline tests:** 24 unit tests cover scoring and search, with web search mocked.

```text
proof_score = 0.5 × relevance + 0.2 × domain tier + 0.3 × corroboration
```

The caller currently has to supply each claim and relevance value. `search_web()` leaves these fields at their initial empty values.

## Architecture

Solid lines are implemented components. Dashed lines need a caller or are planned.

```mermaid
flowchart TD
    Q["Search query"] --> S["search.py: search_web()"]
    S --> D["DuckDuckGo via ddgs"]
    D --> E["Evidence records defined in state.py"]
    E -. "planned" .-> L["Planned: LLM extracts claims and relevance"]
    L -.-> C
    U["Caller supplies claim and relevance"] --> C
    E -. "requires caller input" .-> U
    C["scoring.py: score_sources()"] --> T["Domain tier"]
    C --> K["Cross-domain corroboration"]
    T --> G["Weighted proof score and acceptance gate"]
    K --> G
    G --> A["Scored evidence with accepted flag"]
    R["state.py: ResearchState"] -. "planned shared state" .-> W["Planned: LangGraph workflow to answer or abstain"]
    A -.-> W
```

## Tech stack

| Component | Technology |
| --- | --- |
| Language | Python 3.13+ |
| Search | `ddgs` |
| Testing | Python `unittest` |
| Declared for the planned agent, not used yet | LangGraph, LangChain Core, langchain-openrouter, Pydantic, python-dotenv |

## Quickstart

```bash
git clone https://github.com/Durvankur4/Research_agent.git
cd Research_agent
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the offline tests:

```bash
PYTHONPATH=src python -m unittest discover -s src/research_agent -p "test_*.py" -v
```

Search the web (requires internet access):

```bash
PYTHONPATH=src python -c '
from research_agent.search import search_web
for hit in search_web("Mars moons", max_results=4):
    print(hit["domain"], hit["title"])
'
```

Score illustrative evidence:

```bash
PYTHONPATH=src python -c '
from research_agent.scoring import score_sources
sources = [
    {"domain": "nasa.gov", "claim": "Mars has two moons", "relevance": 0.8},
    {"domain": "reuters.com", "claim": "Mars has two moons", "relevance": 0.8},
]
for item in score_sources(sources):
    print(item["domain"], round(item["proof_score"], 2), item["accepted"])
'
```

### Configuration

The current code reads no environment variables. To change the acceptance threshold, pass `threshold` to `score_sources()`.

`.env.example` lists `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `PROOF_THRESHOLD`, `MIN_ACCEPTED` and `MAX_ROUNDS` for the planned agent. Setting them has no effect yet.

## Results / benchmarks

<!-- TODO: add measured results -->
No benchmark results have been recorded. The unit tests check the scoring and search code; they do not measure research quality.

| Measurement | Value |
| --- | --- |
| Precision and recall of accepted sources on N labeled search results | TODO |
| Answer correctness and citation accuracy on N questions, after adding answer generation | TODO |
| Correct abstentions on N questions with insufficient evidence | TODO |
| Median and p95 latency per question | TODO |
| LLM calls and cost per question | TODO |

## Project structure

```text
Research_agent/
├── src/research_agent/
│   ├── search.py          # Web search and domain extraction
│   ├── scoring.py         # Evidence scoring and acceptance rules
│   ├── state.py           # Evidence and workflow state types
│   ├── test_search.py     # Offline search tests
│   └── test_scoring.py    # Offline scoring tests
├── .cursor/plans/         # Design plan for the full agent
├── requirements.txt
├── pyproject.toml
└── .env.example
```

## Roadmap

1. Build the LangGraph workflow to extract claims and relevance, retry weak searches, and write a cited answer or abstain.
2. Connect the workflow to a CLI entry point and load its settings from environment variables.
3. Compare lexical corroboration with semantic similarity, and extend source tiers to domains such as `.gov.in` and `.ac.in`.

## Author

[Durvankur Chavan](https://github.com/Durvankur4)
