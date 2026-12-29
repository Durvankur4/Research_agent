from urllib.parse import urlsplit

def domain_from_url(url: str) -> str:
    host = urlsplit(url).hostname
    if host is None:
        return ""
    return host.lower().removeprefix("www.")
     

assert domain_from_url('https://www.reuters.com/world/mars') == 'reuters.com'