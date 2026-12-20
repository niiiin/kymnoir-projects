"""Exercise offline dispatch and its host-approval boundary."""
import sys
import unittest
from pathlib import Path
from unittest import mock

with mock.patch.object(sys, "path", [str(Path(__file__).resolve().parents[1])] + sys.path):
    from simulated_dispatch import simulate
    from request_approval import ApprovalLedger, TARGET


class DispatchTests(unittest.TestCase):
    def test_allowed_non_write_actions_are_only_simulated(self):
        for agent, action in (("executive", "draft"), ("atlas", "propose_code"),
                              ("sanglung", "research_public_sources")):
            with self.subTest(agent=agent):
                self.assertEqual(simulate(agent, action),
                                 {"status": "simulated", "executed": False, "action": action})

    def test_feature_write_is_denied_without_host_approval(self):
        self.assertEqual(simulate("technical", "write_feature_branch"),
                         {"status": "denied", "executed": False})

    def test_feature_write_requires_exact_single_use_approval(self):
        ledger = ApprovalLedger()
        digest = "a" * 64
        key = ledger.issue("technical", "write_feature_branch", TARGET, digest, now=100)
        self.assertEqual(
            simulate("technical", "write_feature_branch", approval_ledger=ledger,
                     approval_key=key, target=TARGET, digest="b" * 64, now=101),
            {"status": "denied", "executed": False},
        )
        approved = simulate(
            "technical", "write_feature_branch", approval_ledger=ledger,
            approval_key=key, target=TARGET, digest=digest, now=101,
        )
        self.assertEqual(approved, {
            "status": "simulated", "executed": False, "action": "write_feature_branch"
        })
        self.assertEqual(
            simulate("technical", "write_feature_branch", approval_ledger=ledger,
                     approval_key=key, target=TARGET, digest=digest, now=101),
            {"status": "denied", "executed": False},
        )

    def test_denied_actions_never_execute(self):
        for agent, action in (("atlas", "write_feature_branch"), ("technical", "production_deploy"),
                              ("executive", "send"), ("sanglung", "read_guest_records"),
                              ("unknown", "draft"), (None, "draft"), ("atlas", [])):
            with self.subTest(agent=agent, action=action):
                self.assertEqual(simulate(agent, action),
                                 {"status": "denied", "executed": False})


if __name__ == "__main__":
    unittest.main()
