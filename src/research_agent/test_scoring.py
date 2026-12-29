import unittest

from research_agent.scoring import (
    claim_similarity,
    compute_proof_score,
    corroboration,
    domain_tier,
    score_sources,
)


class DomainTierTests(unittest.TestCase):
    def test_gov_and_edu_are_high(self):
        self.assertEqual(domain_tier("irs.gov"), 1.0)
        self.assertEqual(domain_tier("stanford.edu"), 1.0)

    def test_known_sources_are_medium(self):
        self.assertEqual(domain_tier("reuters.com"), 0.6)
        self.assertEqual(domain_tier("en.wikipedia.org"), 0.6)

    def test_other_domains_are_low(self):
        self.assertEqual(domain_tier("randomblog.com"), 0.3)

    def test_domain_check_is_case_insensitive(self):
        self.assertEqual(domain_tier("NASA.GOV"), 1.0)
        self.assertEqual(domain_tier("Reuters.com"), 0.6)


class ClaimSimilarityTests(unittest.TestCase):
    def test_identical_claims(self):
        self.assertEqual(claim_similarity("cats eat fish", "cats eat fish"), 1.0)

    def test_unrelated_claims(self):
        self.assertEqual(claim_similarity("cats eat fish", "cars use fuel"), 0.0)

    def test_empty_claims(self):
        self.assertEqual(claim_similarity("", ""), 0.0)


class CorroborationTests(unittest.TestCase):
    def setUp(self):
        self.nasa = {"domain": "nasa.gov", "claim": "Mars has two moons"}
        self.reuters = {"domain": "reuters.com", "claim": "Mars has two moons"}
        self.same_domain = {"domain": "nasa.gov", "claim": "Mars has two moons"}
        self.blog = {"domain": "blog.com", "claim": "cars use fuel"}

    def test_other_domain_with_same_claim(self):
        self.assertEqual(corroboration(self.nasa, [self.reuters]), 1.0)

    def test_same_domain_does_not_count(self):
        self.assertEqual(corroboration(self.nasa, [self.same_domain]), 0.0)

    def test_no_other_sources(self):
        self.assertEqual(corroboration(self.nasa, []), 0.0)

    def test_match_still_counts_when_a_later_source_disagrees(self):
        self.assertEqual(corroboration(self.nasa, [self.reuters, self.blog]), 1.0)


class ProofScoreTests(unittest.TestCase):
    def test_strong_evidence(self):
        self.assertAlmostEqual(compute_proof_score(0.8, 1.0, 1.0), 0.9)

    def test_weak_evidence(self):
        self.assertAlmostEqual(compute_proof_score(0.8, 0.3, 0.0), 0.46)

class ScoreSourcesTests(unittest.TestCase):
    def hit(self, domain, claim, relevance):
        return {"domain": domain, "claim": claim, "relevance": relevance}

    def test_corroborated_gov_source_is_accepted(self):
        sources = [
            self.hit("nasa.gov", "Mars has two moons", 0.8),
            self.hit("reuters.com", "Mars has two moons", 0.8),
        ]
        scored = score_sources(sources)
        nasa = scored[0]
        self.assertEqual(nasa["tier"], 1.0)
        self.assertEqual(nasa["corroboration"], 1.0)
        self.assertAlmostEqual(nasa["proof_score"], 0.9)
        self.assertTrue(nasa["accepted"])

    def test_low_relevance_is_rejected(self):
        sources = [
            self.hit("nasa.gov", "Mars has two moons", 0.4),
            self.hit("reuters.com", "Mars has two moons", 0.8),
        ]
        scored = score_sources(sources)
        self.assertAlmostEqual(scored[0]["proof_score"], 0.7)
        self.assertFalse(scored[0]["accepted"])

    def test_lone_blog_is_rejected(self):
        scored = score_sources([self.hit("blog.com", "Mars has two moons", 0.8)])
        self.assertAlmostEqual(scored[0]["proof_score"], 0.46)
        self.assertFalse(scored[0]["accepted"])

    def test_original_list_is_unchanged(self):
        sources = [self.hit("blog.com", "Mars has two moons", 0.8)]
        score_sources(sources)
        self.assertNotIn("accepted", sources[0])

if __name__ == "__main__":
    unittest.main()