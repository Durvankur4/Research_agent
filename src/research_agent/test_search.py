import unittest
from unittest.mock import patch
from research_agent.search import domain_from_url, search_web

class DomainFromUrlTests(unittest.TestCase):
    def test_strips_www(self):
        self.assertEqual(
            domain_from_url("https://www.reuters.com/world/mars"),
            "reuters.com",
        )

    def test_keeps_plain_host(self):
        self.assertEqual(domain_from_url("https://nasa.gov/moon"), "nasa.gov")

    def test_lowercases_host(self):
        self.assertEqual(domain_from_url("https://WWW.NASA.GOV/moon"), "nasa.gov")

    def test_drops_port(self):
        self.assertEqual(domain_from_url("https://example.com:443/path"), "example.com")

    def test_bad_url_returns_empty(self):
        self.assertEqual(domain_from_url("not-a-url"), "")




class SearchWebTests(unittest.TestCase):
    @patch("research_agent.search.DDGS")
    def test_maps_hit_to_evidence(self, mock_ddgs):
        mock_ddgs.return_value.text.return_value = [
            {
                "title": "Mars moons",
                "href": "https://www.nasa.gov/mars",
                "body": "Mars has two moons",
            }
        ]

        results = search_web("mars moons", max_results=4)

        self.assertEqual(len(results), 1)
        hit = results[0]
        self.assertEqual(hit["url"], "https://www.nasa.gov/mars")
        self.assertEqual(hit["title"], "Mars moons")
        self.assertEqual(hit["snippet"], "Mars has two moons")
        self.assertEqual(hit["domain"], "nasa.gov")
        self.assertEqual(hit["claim"], "")
        self.assertEqual(hit["relevance"], 0.0)
        self.assertEqual(hit["tier"], 0.0)
        self.assertEqual(hit["corroboration"], 0.0)
        self.assertEqual(hit["proof_score"], 0.0)
        self.assertFalse(hit["accepted"])
        mock_ddgs.return_value.text.assert_called_once_with(
            "mars moons", max_results=4
        )

    @patch("research_agent.search.DDGS")
    def test_empty_results(self, mock_ddgs):
        mock_ddgs.return_value.text.return_value = []
        self.assertEqual(search_web("nothing"), [])


if __name__ == "__main__":
    unittest.main()