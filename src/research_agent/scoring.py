from research_agent.state import Evidence
DOMAINS = {"reuters.com", "en.wikipedia.org"}

def domain_tier(domain: str) -> float:
    domain = domain.lower()
    if domain.endswith(('.gov','.edu')):
        return 1.0
    elif domain in DOMAINS:
        return 0.6
    else:
        return 0.3

# assert domain_tier("stanford.edu") == 1.0
# assert domain_tier("irs.gov") == 1.0
# assert domain_tier("reuters.com") == 0.6
# assert domain_tier("randomblog.com") == 0.3

def claim_similarity(claim1: str, claim2: str) -> float:
    claim1_set = set(claim1.lower().split())
    claim2_set = set(claim2.lower().split())

    numerator = claim1_set.intersection(claim2_set)
    denominator = claim1_set.union(claim2_set)

    return len(numerator)/len(denominator) if denominator else 0.0


# assert claim_similarity("cats eat fish", "cats eat fish") == 1.0
# assert claim_similarity("cats eat fish", "cars use fuel") == 0.0

def corroboration(evidence: Evidence, sources: list[Evidence]) -> float:
    similarity = 0
    for source in sources:
        
        if evidence['domain'] == source['domain']:
            continue
        if claim_similarity(evidence["claim"], source["claim"]) > 0.5:
            return 1.0
    return 0.0

# source1 = {
#     "domain": "nasa.gov",
#     "claim": "Mars has two moons"
# }

# source2 = {
#     "domain": "reuters.com",
#     "claim": "Mars has two moons"
# }

# source3 = {
#     "domain": "nasa.gov",
#     "claim": "Mars has two moons"
# }

# assert corroboration(source1, [source2]) == 1.0
# assert corroboration(source1, [source3]) == 0.0
# assert corroboration(source1, []) == 0.0
# assert corroboration(source1, [source2, {"domain": "blog.com", "claim": "cars use fuel"}]) == 1.0


def compute_proof_score(relevence : float, tier : float ,corroboration_score : float) -> float:
    return 0.5 * relevence + 0.2 * tier + 0.3 * corroboration_score
    
def score_sources(sources : list[Evidence], threshold=0.65) -> list[Evidence]:
    scored : list[Evidence] = []

    for item in sources:
        corroboration_score = corroboration(item,sources)
        tier = domain_tier(item["domain"])
        proof_score = compute_proof_score(item['relevance'], tier, corroboration_score)
        scored.append(
            {
                **item,
                'tier' : tier,
                'corroboration' : corroboration_score,
                'proof_score' : proof_score,
                'accepted' : proof_score >= threshold and item['relevance'] >= 0.5
            }
        )
    return scored