"""Regression tests for the read-only preflight utility."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

# unittest discovery places openclaw/tests on sys.path; add its parent so the
# sibling preflight module can be imported consistently in CI and locally.
OPENCLAW_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OPENCLAW_DIR))
from preflight import check_environment, check_runtime_directory, check_git_branch, run_checks


class PreflightTests(unittest.TestCase):
    def test_environment_check_never_discloses_values(self):
        status, message = check_environment(("BOT_TOKEN",), {"BOT_TOKEN": "synthetic-secret"})
        self.assertEqual(status, "PASS")
        self.assertNotIn("synthetic-secret", message)
        self.assertNotIn("=", message)

    def test_missing_environment_reports_name_only(self):
        status, message = check_environment(("API_KEY",), {})
        self.assertEqual(status, "WARN")
        self.assertIn("API_KEY", message)
        self.assertNotIn("value", message.lower())

    def test_runtime_directory_is_read_only_inspection(self):
        with tempfile.TemporaryDirectory() as directory:
            before = set(os.listdir(directory))
            self.assertEqual(check_runtime_directory(directory)[0], "PASS")
            self.assertEqual(set(os.listdir(directory)), before)

    def test_missing_runtime_directory_warns(self):
        status, _ = check_runtime_directory("/path/that/does/not/exist/kymcore")
        self.assertEqual(status, "WARN")

    def test_non_directory_fails(self):
        with tempfile.NamedTemporaryFile() as file:
            self.assertEqual(check_runtime_directory(file.name)[0], "FAIL")

    def test_git_branch_check_does_not_modify_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            before = set(os.listdir(directory))
            status, _ = check_git_branch(directory)
            self.assertIn(status, {"WARN", "FAIL"})
            self.assertEqual(set(os.listdir(directory)), before)

    def test_run_checks_returns_status_and_messages_only(self):
        with tempfile.TemporaryDirectory() as directory:
            results = run_checks(directory, ("OPTIONAL_TEST_SETTING",))
        self.assertEqual(len(results), 4)
        self.assertTrue(all(status in {"PASS", "WARN", "FAIL"} for status, _ in results))


if __name__ == "__main__":
    unittest.main()
