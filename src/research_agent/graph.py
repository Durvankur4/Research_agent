from ddgs.exceptions import DDGSException

from research_agent.state import ResearchState
from research_agent.search import search_round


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