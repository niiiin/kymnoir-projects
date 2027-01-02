"""Regression tests for the read-only preflight utility."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

OPENCLAW_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OPENCLAW_DIR))
from preflight import check_environment, check_runtime_directory, check_runtime_permissions, check_git_branch, run_checks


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

    def test_runtime_directory_symlink_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            target.mkdir()
            link = Path(directory) / "runtime-link"
            link.symlink_to(target, target_is_directory=True)
            status, message = check_runtime_directory(link)
            self.assertEqual(status, "FAIL")
            self.assertIn("symbolic-link component", message)

    def test_parent_directory_symlink_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "real-parent"
            target.mkdir()
            (target / "runtime").mkdir()
            alias = root / "linked-parent"
            alias.symlink_to(target, target_is_directory=True)
            status, message = check_runtime_directory(alias / "runtime")
            self.assertEqual(status, "FAIL")
            self.assertIn("linked-parent", message)
            self.assertIn("symbolic-link component", message)

    def test_permissions_check_rejects_parent_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "real"
            target.mkdir()
            (target / "runtime").mkdir()
            alias = root / "alias"
            alias.symlink_to(target, target_is_directory=True)
            status, message = check_runtime_permissions(alias / "runtime")
            self.assertEqual(status, "FAIL")
            self.assertIn("symbolic-link component", message)

    def test_missing_runtime_directory_warns(self):
        status, _ = check_runtime_directory("/path/that/does/not/exist/kymcore")
        self.assertEqual(status, "WARN")

    def test_non_directory_fails(self):
        with tempfile.NamedTemporaryFile() as file:
            self.assertEqual(check_runtime_directory(file.name)[0], "FAIL")

    def test_group_or_world_writable_runtime_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o777)
            status, message = check_runtime_permissions(directory)
            self.assertEqual(status, "FAIL")
            self.assertIn("writable", message)

    def test_root_runtime_identity_warns(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("preflight.os.geteuid", return_value=0):
                status, message = check_runtime_permissions(directory)
            self.assertEqual(status, "WARN")
            self.assertIn("root", message)

    def test_runtime_owner_mismatch_warns(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("preflight.os.geteuid", return_value=os.geteuid() + 1):
                status, message = check_runtime_permissions(directory)
            self.assertEqual(status, "WARN")
            self.assertIn("not owned", message)

    def test_runtime_security_check_does_not_change_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            before = Path(directory).stat().st_mode
            check_runtime_permissions(directory)
            self.assertEqual(Path(directory).stat().st_mode, before)

    def test_git_branch_check_does_not_modify_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            before = set(os.listdir(directory))
            status, _ = check_git_branch(directory)
            self.assertIn(status, {"WARN", "FAIL"})
            self.assertEqual(set(os.listdir(directory)), before)

    def test_run_checks_does_not_assume_runtime_is_git_checkout(self):
        with tempfile.TemporaryDirectory() as runtime:
            with patch("preflight.check_git_branch") as branch_check:
                results = run_checks(runtime)
        self.assertEqual(len(results), 4)
        branch_check.assert_not_called()

    def test_explicit_repository_path_is_used_for_branch_probe(self):
        with tempfile.TemporaryDirectory() as runtime, tempfile.TemporaryDirectory() as checkout:
            with patch("preflight.check_git_branch", return_value=("PASS", "feature branch")) as branch_check:
                results = run_checks(runtime, repo_dir=checkout)
        self.assertEqual(len(results), 5)
        branch_check.assert_called_once_with(checkout)
        self.assertEqual(results[-1], ("PASS", "feature branch"))

    def test_preflight_shell_does_not_execute_openclaw(self):
        script = OPENCLAW_DIR / "scripts" / "preflight.sh"
        body = script.read_text(encoding="utf-8")
        self.assertNotIn("openclaw --version", body)
        self.assertNotIn("openclaw gateway status", body)
        self.assertIn("deliberately never executed", body)

    def test_host_inventory_script_contains_no_active_probes(self):
        script = OPENCLAW_DIR / "scripts" / "check-live-host-readiness.sh"
        body = script.read_text(encoding="utf-8")
        self.assertNotIn("https://", body)
        self.assertNotIn("curl ", body)
        self.assertNotIn("openclaw gateway status", body)
        self.assertIn("installed (not executed)", body)
        self.assertIn("No network or service checks were performed", body)


    def test_runtime_directory_fails_closed_when_symlink_check_is_denied(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("preflight.Path.lstat", side_effect=PermissionError("inspection denied")):
                status, message = check_runtime_directory(directory)
            self.assertEqual(status, "FAIL")
            self.assertIn("could not be verified", message)

    def test_runtime_permissions_fail_closed_when_stat_is_denied(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("preflight.Path.stat", side_effect=PermissionError("metadata denied")):
                status, message = check_runtime_permissions(directory)
            self.assertEqual(status, "FAIL")
            self.assertIn("could not be verified", message)

    def test_runtime_permissions_fail_closed_when_symlink_check_is_denied(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("preflight.Path.lstat", side_effect=PermissionError("inspection denied")):
                status, message = check_runtime_permissions(directory)
            self.assertEqual(status, "FAIL")
            self.assertIn("could not be verified", message)


if __name__ == "__main__":
    unittest.main()
