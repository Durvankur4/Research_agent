import operator
from typing import TypedDict,Annotated

class Evidence(TypedDict):
    url : str
    title : str
    snippet : str
    domain : str
    claim : str
    relevance : float 
    tier : float
    corroboration : float
    proof_score : float
    accepted : bool

class ResearchState(TypedDict , total = False):
    question : str
    queries : list[str]
    search_round : int
    sources : list[Evidence]
    accepted : list[Evidence]
    rejected : list[Evidence]
    answer : str
    confidence : float
    abstained : bool
    trace : Annotated[list[str],operator.add]