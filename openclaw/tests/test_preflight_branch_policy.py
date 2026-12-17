"""Focused regression tests for preflight branch safety policy.

These tests mock Git output and never inspect or modify a real repository.
"""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preflight import check_git_branch


class PreflightBranchPolicyTests(unittest.TestCase):
    @patch("preflight.subprocess.run")
    def test_main_branch_is_warning(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=["git"], returncode=0, stdout="main\n", stderr=""
        )
        status, message = check_git_branch(".")
        self.assertEqual(status, "WARN")
        self.assertIn("main", message)

    @patch("preflight.subprocess.run")
    def test_master_branch_is_warning(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=["git"], returncode=0, stdout="master\n", stderr=""
        )
        status, message = check_git_branch(".")
        self.assertEqual(status, "WARN")
        self.assertIn("master", message)

    @patch("preflight.subprocess.run")
    def test_feature_branch_is_pass(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=["git"], returncode=0, stdout="feature/kymcore-openclaw-bootstrap\n", stderr=""
        )
        status, message = check_git_branch(".")
        self.assertEqual(status, "PASS")
        self.assertIn("feature/kymcore-openclaw-bootstrap", message)

    @patch("preflight.subprocess.run", side_effect=subprocess.TimeoutExpired("git", 3))
    def test_git_timeout_degrades_to_warning(self, run):
        status, message = check_git_branch(".")
        self.assertEqual(status, "WARN")
        self.assertIn("could not be determined", message)

    @patch("preflight.subprocess.run")
    def test_branch_probe_is_read_only_git_query(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=["git"], returncode=0, stdout="feature/test\n", stderr=""
        )
        check_git_branch(".")
        args = run.call_args.args[0]
        self.assertEqual(args[-2:], ["branch", "--show-current"])
        self.assertTrue(run.call_args.kwargs["capture_output"])
        self.assertTrue(run.call_args.kwargs["check"])


if __name__ == "__main__":
    unittest.main()
