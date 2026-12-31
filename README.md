# Research Agent

Ask a question. The agent searches the web, scores each hit in Python, and answers only from sources that pass the proof bar. If the evidence is too weak after two rounds, it abstains.


![Example run](example.png)

GitHub Pages landing page: `docs/index.html`. After Pages is enabled it will be at https://durvankur4.github.io/Research_agent/ and will link to the Streamlit app.


## Proof score

```text
proof_score = 0.5 × relevance + 0.2 × domain tier + 0.3 × corroboration
```

A hit is accepted only when `proof_score >= 0.65` and `relevance >= 0.5`. Confidence is the mean proof score of the accepted hits. The model never sets the score.

## Setup

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Put your OpenRouter key in `.env`. Free models are rate-limited, so one question should stay within a few calls.

## Run

```bash
PYTHONPATH=src python -m research_agent.main "How many moons does Mars have?"
```

The command prints the trace, accepted and rejected sources, the answer or abstention, and the confidence.

Or run the Streamlit page:

```bash
PYTHONPATH=src streamlit run streamlit_app.py
```

The page shows progress during a run, allows one graph run per click, and caps the demo at 3 runs per day.

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s src/research_agent -p "test_*.py" -v
```

These tests mock search and the model. They do not need an API key.

## Author

[Durvankur Chavan](https://github.com/Durvankur4)
