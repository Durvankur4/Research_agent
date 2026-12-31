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
    sources = state.get("sources", [])
    items = []

    if sources:
        lines = []
        for i, source in enumerate(sources):
            lines.append(f"{i}. {source['title']}: {source['snippet']}")
        numbered = "\n".join(lines)

        prompt = (
            f"Question: {state['question']}\n\n"
            f"Sources:\n{numbered}\n\n"
            "For each source, give a relevance from 0 to 1 and a short claim "
            "of at most 8 words stating what the source says about the question. "
            "Use the exact same wording for sources that agree.\n"
            'Reply with only JSON: {"items": [{"index": 0, "claim": "...", "relevance": 0.9}]}'
        )

        try:
            items = ask_json(prompt).get("items", [])
        except ValueError:
            items = []

    by_index = {item["index"]: item for item in items}

    filled = []
    for i, source in enumerate(sources):
        item = by_index.get(i, {})
        filled.append({
            **source,
            "claim": item.get("claim", ""),
            "relevance": float(item.get("relevance", 0.0)),
        })

    scored = score_sources(filled, threshold=PROOF_THRESHOLD)
    accepted = [hit for hit in scored if hit["accepted"]]
    rejected = [hit for hit in scored if not hit["accepted"]]

    return {
        "sources": scored,
        "accepted": accepted,
        "rejected": rejected,
        "trace": [
            f"scored {len(scored)} sources: {len(accepted)} accepted, {len(rejected)} rejected"
        ],
    }


def route_after_score(state: ResearchState) -> str:
    if len(state.get("accepted", [])) >= MIN_ACCEPTED:
        return "write_answer"
    if state.get("search_round", 0) < MAX_ROUNDS:
        return "plan_search"
    return "abstain"


def write_answer(state: ResearchState) -> dict:
    accepted = state["accepted"]
    evidence = "\n".join(
        f"- {hit['claim']} ({hit['url']})" for hit in accepted
    )
    prompt = (
        f"Question: {state['question']}\n\n"
        f"Accepted evidence:\n{evidence}\n\n"
        "Answer the question using only these facts. Do not list sources."
    )
    text = get_llm().invoke(prompt).content
    sources = "\n".join(hit["url"] for hit in accepted)
    answer = f"{text}\n\nSources:\n{sources}"
    confidence = sum(hit["proof_score"] for hit in accepted) / len(accepted)
    return {
        "answer": answer,
        "confidence": confidence,
        "abstained": False,
        "trace": [f"wrote answer from {len(accepted)} accepted sources"],
    }


def abstain(state: ResearchState) -> dict:
    rejected = sorted(
        state.get("rejected", []),
        key=lambda hit: hit["proof_score"],
        reverse=True,
    )[:3]
    lines = [
        f"{hit['url']} {hit['proof_score']:.2f}" for hit in rejected
    ]
    answer = "Not enough evidence to answer."
    if lines:
        answer += "\nBest rejected sources:\n" + "\n".join(lines)
    return {
        "answer": answer,
        "confidence": 0.0,
        "abstained": True,
        "trace": ["abstained: not enough accepted evidence"],
    }


def build_graph():
    graph = StateGraph(ResearchState)
    graph.add_node("plan_search", plan_search)
    graph.add_node("web_search", web_search)
    graph.add_node("score_evidence", score_evidence)
    graph.add_node("write_answer", write_answer)
    graph.add_node("abstain", abstain)
    graph.add_edge(START, "plan_search")
    graph.add_edge("plan_search", "web_search")
    graph.add_edge("web_search", "score_evidence")
    graph.add_conditional_edges(
        "score_evidence",
        route_after_score,
        ["plan_search", "write_answer", "abstain"],
    )
    graph.add_edge("write_answer", END)
    graph.add_edge("abstain", END)
    return graph.compile(checkpointer=MemorySaver())
