"""Regression tests for the offline owner-approval decision."""
import sys
import unittest
from pathlib import Path
from unittest import mock

with mock.patch.object(sys, "path", [str(Path(__file__).resolve().parents[1])] + sys.path):
    from owner_approval import approved_for_simulation


class OwnerApprovalTests(unittest.TestCase):
    def test_write_requires_exact_true(self):
        for value in (False, None, 1, "true", [], {}):
            with self.subTest(value=value):
                self.assertFalse(approved_for_simulation("technical", "write_feature_branch", value))
        self.assertFalse(approved_for_simulation("technical", "write_feature_branch"))
        self.assertTrue(approved_for_simulation("technical", "write_feature_branch", True))

    def test_approval_cannot_expand_permissions(self):
        for agent, action in (
            ("atlas", "write_feature_branch"),
            ("technical", "production_deploy"),
            ("executive", "send"),
            ("sanglung", "read_guest_records"),
            ("unknown", "draft"),
            (None, "draft"),
            ("technical", []),
        ):
            with self.subTest(agent=agent, action=action):
                self.assertFalse(approved_for_simulation(agent, action, True))

    def test_permitted_read_and_draft_need_no_approval(self):
        self.assertTrue(approved_for_simulation("technical", "read_repo"))
        self.assertTrue(approved_for_simulation("executive", "draft"))


if __name__ == "__main__":
    unittest.main()
