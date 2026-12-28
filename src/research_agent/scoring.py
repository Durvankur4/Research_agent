DOMAINS = {"reuters.com", "en.wikipedia.org"}

def domain_tier(domain: str) -> float:
    domain = domain.lower()
    if domain.endswith(('.gov','.edu')):
        return 1.0
    elif domain in DOMAINS:
        return 0.6
    else:
        return 0.3

assert domain_tier("stanford.edu") == 1.0
assert domain_tier("irs.gov") == 1.0
assert domain_tier("reuters.com") == 0.6
assert domain_tier("randomblog.com") == 0.3