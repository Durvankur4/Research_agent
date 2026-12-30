import os
import unittest
from unittest.mock import patch

from research_agent.llm import get_llm, parse_json_object

class ParseJsonObjectTests(unittest.TestCase):
    def test_parses_plain_object(self):
        self.assertEqual(parse_json_object('{"a": 1}'), {"a": 1})

    def test_strips_surrounding_whitespace(self):
        self.assertEqual(parse_json_object('  {"a": 1}  '), {"a": 1})

    def test_strips_json_markdown_fence(self):
        text = '```json\n{"queries": ["mars moons"]}\n```'
        self.assertEqual(
            parse_json_object(text),
            {"queries": ["mars moons"]},
        )

    def test_strips_plain_markdown_fence(self):
        text = '```\n{"a": 1}\n```'
        self.assertEqual(parse_json_object(text), {"a": 1})

    def test_invalid_json_raises(self):
        with self.assertRaises(ValueError):
            parse_json_object("not json")

    def test_list_raises(self):
        with self.assertRaises(ValueError):
            parse_json_object("[1, 2]")

    def test_number_raises(self):
        with self.assertRaises(ValueError):
            parse_json_object("3")


@patch("research_agent.llm.load_dotenv")
@patch("research_agent.llm.ChatOpenRouter")
class GetLlmTests(unittest.TestCase):
    def set_env(self, **values):
        return patch.dict(os.environ, values, clear=True)

    def test_builds_client_from_env(self, mock_chat, mock_load):
        with self.set_env(OPENROUTER_API_KEY="test-key", OPENROUTER_MODEL="test/model"):
            llm = get_llm()
        mock_load.assert_called_once()
        mock_chat.assert_called_once_with(
            model="test/model", api_key="test-key", temperature=0
        )
        self.assertIs(llm, mock_chat.return_value)

    def test_default_model_when_missing(self, mock_chat, mock_load):
        with self.set_env(OPENROUTER_API_KEY="test-key"):
            get_llm()
        self.assertEqual(mock_chat.call_args.kwargs["model"], "openrouter/free")

    def test_default_model_when_empty(self, mock_chat, mock_load):
        with self.set_env(OPENROUTER_API_KEY="test-key", OPENROUTER_MODEL=""):
            get_llm()
        self.assertEqual(mock_chat.call_args.kwargs["model"], "openrouter/free")

    def test_missing_key_raises(self, mock_chat, mock_load):
        with self.set_env(OPENROUTER_MODEL="test/model"):
            with self.assertRaises(ValueError):
                get_llm()
        mock_chat.assert_not_called()

    def test_empty_key_raises(self, mock_chat, mock_load):
        with self.set_env(OPENROUTER_API_KEY="", OPENROUTER_MODEL="test/model"):
            with self.assertRaises(ValueError):
                get_llm()
        mock_chat.assert_not_called()


if __name__ == "__main__":
    unittest.main()