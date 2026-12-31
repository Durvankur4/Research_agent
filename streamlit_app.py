import os
import sys
import uuid
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from research_agent.graph import build_graph
from research_agent.usage import DAILY_LIMIT, read_used, record_run, remaining


def apply_secrets() -> None:
    for key in (
        "OPENROUTER_API_KEY",
        "OPENROUTER_MODEL",
        "PROOF_THRESHOLD",
        "MIN_ACCEPTED",
        "MAX_ROUNDS",
    ):
        if os.getenv(key):
            continue
        try:
            value = st.secrets[key]
        except Exception:
            continue
        os.environ[key] = str(value)


def run_once(question: str) -> dict:
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    status = st.status("Researching… this can take 30 seconds or more.", expanded=True)
    for event in graph.stream(
        {"question": question},
        config,
        stream_mode="updates",
    ):
        for update in event.values():
            for line in update.get("trace", []):
                status.write(line)
    status.update(label="Done", state="complete")
    return graph.get_state(config).values


apply_secrets()

st.set_page_config(page_title="Research Agent", page_icon="🔎")
st.title("Research Agent")
st.write(
    "Ask a question. The agent searches the web and answers only from sources "
    "that pass a proof score. Free models are slow and capped, so each click "
    "runs once, and this demo allows 3 runs per day."
)

used = read_used()
left = remaining()
st.metric("Runs today", f"{used} / {DAILY_LIMIT}")
st.caption(f"{left} run{'s' if left != 1 else ''} left today.")

if "result" not in st.session_state:
    st.session_state.result = None

with st.form("ask"):
    question = st.text_input(
        "Question",
        placeholder="How many moons does Mars have?",
    )
    submitted = st.form_submit_button(
        "Research",
        disabled=left == 0,
    )

if submitted:
    question = question.strip()
    if not question:
        st.warning("Type a question first.")
    elif remaining() == 0:
        st.error("Daily limit reached. Come back tomorrow.")
    else:
        record_run()
        try:
            st.session_state.result = run_once(question)
        except Exception as err:
            st.session_state.result = None
            st.error(f"Run failed: {err}")
        st.rerun()

result = st.session_state.result
if result:
    st.subheader("Answer")
    st.write(result.get("answer", ""))
    st.write(f"Confidence: {result.get('confidence', 0.0):.2f}")
    st.write(f"Abstained: {result.get('abstained')}")

    st.subheader("Accepted")
    accepted = result.get("accepted") or []
    if not accepted:
        st.write("None")
    for hit in accepted:
        st.write(f"{hit['proof_score']:.2f}  {hit['url']}")

    st.subheader("Rejected")
    rejected = result.get("rejected") or []
    if not rejected:
        st.write("None")
    for hit in rejected:
        st.write(f"{hit['proof_score']:.2f}  {hit['url']}")

    st.subheader("Trace")
    for line in result.get("trace") or []:
        st.write(line)
