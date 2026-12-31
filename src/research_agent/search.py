from urllib.parse import urlsplit
from research_agent.state import Evidence
from ddgs import DDGS
from ddgs.exceptions import DDGSException


def domain_from_url(url: str) -> str:
    host = urlsplit(url).hostname
    if host is None:
        return ""
    return host.lower().removeprefix("www.")
     

# assert domain_from_url('https://www.reuters.com/world/mars') == 'reuters.com'

def search_web(query: str, max_results: int = 4) -> list[Evidence]:
    sources : list[Evidence] = []
    
    ddgs = DDGS().text(query, max_results=max_results)

    for item in ddgs:
        url = item.get('href')

        hit : Evidence = {
        'url' : url,
        'title' : item['title'],
        'snippet' : item['body'],
        'domain' : domain_from_url(url),
        'claim' : "",
        'relevance' : 0.0 ,
        'tier' : 0.0,
        'corroboration' : 0.0,
        'proof_score' : 0.0,
        'accepted' : False
        }
        sources.append(hit)
        

    return sources

def search_round(queries: list[str], per_query: int = 4, cap: int = 8) -> list[Evidence]:
    url_set = set()
    unique_sources : list[Evidence] = []
    last_error = None
    for query in queries:
        try:
            sources = search_web(query, max_results=per_query)
        except DDGSException as err:
            last_error = err
            continue
        for source in sources:
            if not source.get("url"):
                continue

            if source.get('url') in url_set :
                continue
            else:
                url_set.add(source.get('url'))
                unique_sources.append(source)

            if len(unique_sources) == cap:
                return unique_sources

    if not unique_sources and last_error is not None:
        raise last_error
    return unique_sources
