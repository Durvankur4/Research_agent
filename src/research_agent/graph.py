import os

from ddgs.exceptions import DDGSException
from dotenv import load_dotenv
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from research_agent.llm import ask_json, get_llm
from research_agent.scoring import score_sources
from research_agent.search import search_round
from research_agent.state import ResearchState

load_dotenv()
PROOF_THRESHOLD = float(os.getenv("PROOF_THRESHOLD") or 0.65)
MIN_ACCEPTED = int(os.getenv("MIN_ACCEPTED") or 2)
MAX_ROUNDS = int(os.getenv("MAX_ROUNDS") or 2)



def plan_search(state: ResearchState) -> dict:
    question = state['question']
    prompt = f"Write up to 3 short web search queries to answer this question: '{question}'. "
    prompt += 'Reply with only JSON in this format: {"queries": ["query 1", "query 2"]}'

    old_queries = state.get("queries")
    if old_queries:
        rejected_claims = [item["claim"] for item in state.get("rejected", [])]
        prompt += f"\nThese queries did not find enough evidence: {old_queries}"
        prompt += f"\nThese claims were rejected: {rejected_claims}"
        prompt += "\nWrite different queries this time."

    try:
        queries = ask_json(prompt).get("queries")
    except ValueError:
        queries = None

    if not isinstance(queries, list) or not queries:
        queries = [question]

    queries = queries[:3]

    return {
        "queries": queries,
        "trace": [f"planned queries: {queries}"],
    }

def web_search(state: ResearchState) -> dict:
    round_num = state.get('search_round', 0) + 1
    queries = state['queries']
    trace = []

    try:
        hits = search_round(queries)
        trace.append(f"round {round_num}: found {len(hits)} sources")
    except DDGSException as err:
        hits = []
        trace.append(f"round {round_num}: search failed: {err}")

    return {
        "sources": hits,
        "search_round": round_num,
        "trace": trace,
    }


def score_evidence(state: ResearchState) -> dict:
    ...


def route_after_score(state: ResearchState) -> str:
    ...


def write_answer(state: ResearchState) -> dict:
    ...


def abstain(state: ResearchState) -> dict:
    ...


def build_graph():
    ...