import unittest

from research_agent.llm import parse_json_object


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


if __name__ == "__main__":
    unittest.main()