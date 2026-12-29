from urllib.parse import urlsplit
from research_agent.state import Evidence
from ddgs import DDGS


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
        url = item['href']

        hit : Evidence = {
        'url' : item['href'],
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