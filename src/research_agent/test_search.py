import unittest
from unittest.mock import patch

from ddgs.exceptions import DDGSException

from research_agent.search import domain_from_url, search_web, search_round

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


class SearchRoundTests(unittest.TestCase):
    def hit(self, url):
        return {
            "url": url,
            "title": "t",
            "snippet": "s",
            "domain": "example.com",
            "claim": "",
            "relevance": 0.0,
            "tier": 0.0,
            "corroboration": 0.0,
            "proof_score": 0.0,
            "accepted": False,
        }

    @patch("research_agent.search.search_web")
    def test_dedupes_same_url_across_queries(self, mock_search):
        mock_search.side_effect = [
            [self.hit("https://nasa.gov/a"), self.hit("https://reuters.com/b")],
            [self.hit("https://nasa.gov/a"), self.hit("https://blog.com/c")],
        ]
        results = search_round(["q1", "q2"])
        self.assertEqual(
            [item["url"] for item in results],
            [
                "https://nasa.gov/a",
                "https://reuters.com/b",
                "https://blog.com/c",
            ],
        )

    @patch("research_agent.search.search_web")
    def test_stops_at_cap(self, mock_search):
        mock_search.return_value = [
            self.hit("https://a.com/1"),
            self.hit("https://a.com/2"),
            self.hit("https://a.com/3"),
        ]
        results = search_round(["q1", "q2"], cap=2)
        self.assertEqual(len(results), 2)
        mock_search.assert_called_once_with("q1", max_results=4)

    @patch("research_agent.search.search_web")
    def test_skips_empty_url(self, mock_search):
        mock_search.return_value = [
            self.hit(""),
            self.hit("https://nasa.gov/a"),
        ]
        results = search_round(["q1"])
        self.assertEqual([item["url"] for item in results], ["https://nasa.gov/a"])

    @patch("research_agent.search.search_web")
    def test_empty_queries_returns_empty(self, mock_search):
        self.assertEqual(search_round([]), [])
        mock_search.assert_not_called()

    @patch("research_agent.search.search_web")
    def test_skips_failed_query_and_keeps_later_hits(self, mock_search):
        mock_search.side_effect = [
            DDGSException("No results found."),
            [self.hit("https://nasa.gov/a")],
        ]
        results = search_round(["bad query", "good query"])
        self.assertEqual([item["url"] for item in results], ["https://nasa.gov/a"])

    @patch("research_agent.search.search_web")
    def test_raises_when_every_query_fails(self, mock_search):
        mock_search.side_effect = DDGSException("No results found.")
        with self.assertRaises(DDGSException):
            search_round(["q1", "q2"])


if __name__ == "__main__":
    unittest.main()