import unittest
from unittest.mock import patch

from ddgs.exceptions import DDGSException

from research_agent.graph import web_search


@patch("research_agent.graph.search_round")
class WebSearchTests(unittest.TestCase):
    def setUp(self):
        self.hits = [{"url": "https://nasa.gov/a"}, {"url": "https://reuters.com/b"}]

    def test_searches_with_queries_from_state(self, mock_search):
        mock_search.return_value = self.hits
        web_search({"queries": ["mars moons"]})
        mock_search.assert_called_once_with(["mars moons"])

    def test_returns_hits_as_sources(self, mock_search):
        mock_search.return_value = self.hits
        out = web_search({"queries": ["mars moons"]})
        self.assertEqual(out["sources"], self.hits)

    def test_first_round_is_one(self, mock_search):
        mock_search.return_value = self.hits
        out = web_search({"queries": ["mars moons"]})
        self.assertEqual(out["search_round"], 1)

    def test_increments_existing_round(self, mock_search):
        mock_search.return_value = self.hits
        out = web_search({"queries": ["mars moons"], "search_round": 1})
        self.assertEqual(out["search_round"], 2)

    def test_returns_only_new_trace_message(self, mock_search):
        mock_search.return_value = self.hits
        out = web_search({"queries": ["mars moons"], "trace": ["old message"]})
        self.assertIsInstance(out["trace"], list)
        self.assertEqual(len(out["trace"]), 1)
        self.assertNotIn("old message", out["trace"])

    def test_returns_only_changed_keys(self, mock_search):
        mock_search.return_value = self.hits
        out = web_search({"question": "q", "queries": ["mars moons"]})
        self.assertEqual(set(out), {"sources", "search_round", "trace"})

    def test_search_error_gives_empty_sources(self, mock_search):
        mock_search.side_effect = DDGSException("rate limited")
        out = web_search({"queries": ["mars moons"]})
        self.assertEqual(out["sources"], [])
        self.assertEqual(out["search_round"], 1)
        self.assertIn("rate limited", out["trace"][0])


if __name__ == "__main__":
    unittest.main()