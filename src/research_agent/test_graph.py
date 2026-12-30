import unittest
from unittest.mock import patch

from ddgs.exceptions import DDGSException
from langchain_core.messages import AIMessage

from research_agent.graph import (
    abstain,
    build_graph,
    plan_search,
    route_after_score,
    score_evidence,
    web_search,
    write_answer,
)


def make_hit(domain="nasa.gov", **changes):
    hit = {
        "url": f"https://{domain}/page",
        "title": f"Title from {domain}",
        "snippet": f"Snippet from {domain}",
        "domain": domain,
        "claim": "",
        "relevance": 0.0,
        "tier": 0.0,
        "corroboration": 0.0,
        "proof_score": 0.0,
        "accepted": False,
    }
    hit.update(changes)
    return hit


@patch("research_agent.graph.ask_json")
class PlanSearchTests(unittest.TestCase):
    def test_returns_queries_from_model(self, mock_ask):
        mock_ask.return_value = {"queries": ["mars moons", "phobos"]}
        out = plan_search({"question": "How many moons does Mars have?"})
        self.assertEqual(out["queries"], ["mars moons", "phobos"])
        self.assertEqual(set(out), {"queries", "trace"})
        self.assertEqual(len(out["trace"]), 1)

    def test_prompt_includes_question(self, mock_ask):
        mock_ask.return_value = {"queries": ["mars moons"]}
        plan_search({"question": "How many moons does Mars have?"})
        prompt = mock_ask.call_args.args[0]
        self.assertIn("How many moons does Mars have?", prompt)

    def test_keeps_at_most_three(self, mock_ask):
        mock_ask.return_value = {"queries": ["a", "b", "c", "d"]}
        out = plan_search({"question": "q"})
        self.assertEqual(out["queries"], ["a", "b", "c"])

    def test_retry_prompt_includes_old_queries_and_rejected_claims(self, mock_ask):
        mock_ask.return_value = {"queries": ["new query"]}
        plan_search({
            "question": "q",
            "queries": ["old query"],
            "rejected": [make_hit(claim="weak claim")],
        })
        prompt = mock_ask.call_args.args[0]
        self.assertIn("old query", prompt)
        self.assertIn("weak claim", prompt)

    def test_falls_back_on_bad_json(self, mock_ask):
        mock_ask.side_effect = ValueError("bad json")
        self.assertEqual(plan_search({"question": "q"})["queries"], ["q"])

    def test_falls_back_on_unusable_queries(self, mock_ask):
        for reply in [{}, {"queries": []}, {"queries": "just text"}]:
            mock_ask.return_value = reply
            self.assertEqual(plan_search({"question": "q"})["queries"], ["q"])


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


@patch("research_agent.graph.PROOF_THRESHOLD", 0.65)
@patch("research_agent.graph.ask_json")
class ScoreEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.state = {
            "question": "How many moons does Mars have?",
            "sources": [make_hit("nasa.gov"), make_hit("reuters.com"), make_hit("blog.com")],
        }
        self.reply = {"items": [
            {"index": 0, "claim": "Mars has two moons", "relevance": 1.0},
            {"index": 1, "claim": "Mars has two moons", "relevance": 1.0},
            {"index": 2, "claim": "Cars use fuel", "relevance": 0.1},
        ]}

    def test_one_model_call_for_all_sources(self, mock_ask):
        mock_ask.return_value = self.reply
        score_evidence(self.state)
        mock_ask.assert_called_once()
        prompt = mock_ask.call_args.args[0]
        self.assertIn("How many moons does Mars have?", prompt)
        self.assertIn("Snippet from blog.com", prompt)

    def test_splits_accepted_and_rejected(self, mock_ask):
        mock_ask.return_value = self.reply
        out = score_evidence(self.state)
        self.assertEqual([s["domain"] for s in out["accepted"]], ["nasa.gov", "reuters.com"])
        self.assertEqual([s["domain"] for s in out["rejected"]], ["blog.com"])
        self.assertEqual(len(out["sources"]), 3)
        self.assertEqual(len(out["trace"]), 1)

    def test_fills_claim_and_scores(self, mock_ask):
        mock_ask.return_value = self.reply
        first = score_evidence(self.state)["sources"][0]
        self.assertEqual(first["claim"], "Mars has two moons")
        self.assertEqual(first["relevance"], 1.0)
        self.assertAlmostEqual(first["proof_score"], 1.0)

    def test_matches_items_by_index(self, mock_ask):
        mock_ask.return_value = {"items": list(reversed(self.reply["items"]))}
        out = score_evidence(self.state)
        self.assertEqual(out["sources"][2]["claim"], "Cars use fuel")

    def test_missing_item_gets_zero_relevance(self, mock_ask):
        mock_ask.return_value = {"items": self.reply["items"][:1]}
        out = score_evidence(self.state)
        self.assertEqual(out["sources"][1]["relevance"], 0.0)
        self.assertEqual(out["sources"][1]["claim"], "")

    def test_bad_json_rejects_everything(self, mock_ask):
        mock_ask.side_effect = ValueError("bad json")
        out = score_evidence(self.state)
        self.assertEqual(out["accepted"], [])
        self.assertEqual(len(out["rejected"]), 3)

    def test_no_sources_skips_model(self, mock_ask):
        out = score_evidence({"question": "q", "sources": []})
        mock_ask.assert_not_called()
        self.assertEqual(out["accepted"], [])
        self.assertEqual(out["rejected"], [])

    def test_uses_configured_threshold(self, mock_ask):
        mock_ask.return_value = self.reply
        with patch("research_agent.graph.PROOF_THRESHOLD", 0.95):
            out = score_evidence(self.state)
        self.assertEqual([s["domain"] for s in out["accepted"]], ["nasa.gov"])


@patch("research_agent.graph.MAX_ROUNDS", 2)
@patch("research_agent.graph.MIN_ACCEPTED", 2)
class RouteAfterScoreTests(unittest.TestCase):
    def test_enough_proof_writes_answer(self):
        state = {"accepted": [make_hit(), make_hit()], "search_round": 1}
        self.assertEqual(route_after_score(state), "write_answer")

    def test_enough_proof_on_last_round_writes_answer(self):
        state = {"accepted": [make_hit(), make_hit()], "search_round": 2}
        self.assertEqual(route_after_score(state), "write_answer")

    def test_too_little_proof_searches_again(self):
        state = {"accepted": [make_hit()], "search_round": 1}
        self.assertEqual(route_after_score(state), "plan_search")

    def test_out_of_rounds_abstains(self):
        state = {"accepted": [make_hit()], "search_round": 2}
        self.assertEqual(route_after_score(state), "abstain")


@patch("research_agent.graph.get_llm")
class WriteAnswerTests(unittest.TestCase):
    def setUp(self):
        self.state = {
            "question": "How many moons does Mars have?",
            "accepted": [
                make_hit("nasa.gov", claim="Mars has two moons", proof_score=1.0),
                make_hit("reuters.com", claim="Mars has two moons", proof_score=0.8),
            ],
            "rejected": [make_hit("blog.com", claim="Cars use fuel")],
        }

    def run_node(self, mock_get_llm):
        llm = mock_get_llm.return_value
        llm.invoke.return_value = AIMessage(content="Mars has two moons.")
        return write_answer(self.state), llm.invoke.call_args.args[0]

    def test_prompt_uses_only_accepted_evidence(self, mock_get_llm):
        _, prompt = self.run_node(mock_get_llm)
        self.assertIn("How many moons does Mars have?", prompt)
        self.assertIn("Mars has two moons", prompt)
        self.assertIn("https://nasa.gov/page", prompt)
        self.assertNotIn("Cars use fuel", prompt)
        self.assertNotIn("blog.com", prompt)

    def test_answer_has_model_text_and_sources(self, mock_get_llm):
        out, _ = self.run_node(mock_get_llm)
        self.assertIn("Mars has two moons.", out["answer"])
        self.assertIn("https://nasa.gov/page", out["answer"])
        self.assertIn("https://reuters.com/page", out["answer"])

    def test_confidence_is_mean_proof_score(self, mock_get_llm):
        out, _ = self.run_node(mock_get_llm)
        self.assertAlmostEqual(out["confidence"], 0.9)
        self.assertFalse(out["abstained"])
        self.assertEqual(len(out["trace"]), 1)


class AbstainTests(unittest.TestCase):
    def test_abstains_with_zero_confidence(self):
        out = abstain({"question": "q", "rejected": []})
        self.assertTrue(out["abstained"])
        self.assertEqual(out["confidence"], 0.0)
        self.assertTrue(out["answer"])
        self.assertEqual(len(out["trace"]), 1)

    def test_lists_three_best_rejected(self):
        rejected = [
            make_hit("a.com", proof_score=0.1),
            make_hit("b.com", proof_score=0.4),
            make_hit("c.com", proof_score=0.2),
            make_hit("d.com", proof_score=0.3),
        ]
        answer = abstain({"question": "q", "rejected": rejected})["answer"]
        self.assertNotIn("a.com", answer)
        self.assertIn("0.4", answer)
        self.assertLess(answer.index("b.com"), answer.index("d.com"))
        self.assertLess(answer.index("d.com"), answer.index("c.com"))


@patch("research_agent.graph.PROOF_THRESHOLD", 0.65)
@patch("research_agent.graph.MAX_ROUNDS", 2)
@patch("research_agent.graph.MIN_ACCEPTED", 2)
@patch("research_agent.graph.get_llm")
@patch("research_agent.graph.search_round")
@patch("research_agent.graph.ask_json")
class BuildGraphTests(unittest.TestCase):
    def run_graph(self):
        graph = build_graph()
        config = {"configurable": {"thread_id": "test"}}
        result = graph.invoke({"question": "How many moons does Mars have?"}, config)
        saved = graph.get_state(config).values
        self.assertEqual(saved["answer"], result["answer"])
        return result

    def test_answers_when_proof_is_strong(self, mock_ask, mock_search, mock_get_llm):
        mock_ask.side_effect = [
            {"queries": ["mars moons"]},
            {"items": [
                {"index": 0, "claim": "Mars has two moons", "relevance": 1.0},
                {"index": 1, "claim": "Mars has two moons", "relevance": 1.0},
            ]},
        ]
        mock_search.return_value = [make_hit("nasa.gov"), make_hit("reuters.com")]
        mock_get_llm.return_value.invoke.return_value = AIMessage(content="Two moons.")

        result = self.run_graph()
        self.assertFalse(result["abstained"])
        self.assertIn("Two moons.", result["answer"])
        self.assertEqual(result["search_round"], 1)
        self.assertEqual(len(result["trace"]), 4)

    def test_retries_then_abstains_without_proof(self, mock_ask, mock_search, mock_get_llm):
        mock_ask.return_value = {"queries": ["mars moons"]}
        mock_search.side_effect = DDGSException("No results found.")

        result = self.run_graph()
        self.assertTrue(result["abstained"])
        self.assertEqual(result["search_round"], 2)
        self.assertEqual(mock_search.call_count, 2)
        self.assertEqual(len(result["trace"]), 7)
        mock_get_llm.assert_not_called()


if __name__ == "__main__":
    unittest.main()