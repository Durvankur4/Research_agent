import tempfile
import unittest
from pathlib import Path

from research_agent.usage import DAILY_LIMIT, read_used, record_run, remaining


class UsageTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "usage.json"

    def test_starts_at_zero(self):
        self.assertEqual(read_used(self.path, "2026-12-31"), 0)
        self.assertEqual(remaining(self.path, "2026-12-31"), DAILY_LIMIT)

    def test_counts_runs_for_the_same_day(self):
        record_run(self.path, "2026-12-31")
        record_run(self.path, "2026-12-31")
        self.assertEqual(read_used(self.path, "2026-12-31"), 2)
        self.assertEqual(remaining(self.path, "2026-12-31"), 1)

    def test_resets_on_a_new_day(self):
        record_run(self.path, "2026-12-31")
        self.assertEqual(read_used(self.path, "2027-01-01"), 0)

    def test_blocks_a_fourth_run(self):
        for _ in range(DAILY_LIMIT):
            record_run(self.path, "2026-12-31")
        with self.assertRaises(RuntimeError):
            record_run(self.path, "2026-12-31")
        self.assertEqual(remaining(self.path, "2026-12-31"), 0)


if __name__ == "__main__":
    unittest.main()
