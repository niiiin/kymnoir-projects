"""Regression coverage for the self-checking offline four-agent demonstration."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline_demo import run_demo


class OfflineDemoTests(unittest.TestCase):
    def test_demo_uses_approval_ledger_and_keeps_denials_non_executing(self):
        records = run_demo()
        self.assertEqual(len(records), 10)
        completed = [record for record in records if record["outcome"] == "mock_completed"]
        denied = [record for record in records if record["outcome"] == "denied"]
        self.assertEqual(len(completed), 4)
        self.assertEqual(len(denied), 6)
        self.assertTrue(all(record["mock_called"] is True for record in completed))
        self.assertTrue(all(record["mock_called"] is False for record in denied))


if __name__ == "__main__":
    unittest.main()
