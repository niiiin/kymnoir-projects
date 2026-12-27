"""Deterministic offline demo; no real tools, credentials, or network.

Run: python openclaw/offline_demo.py
All identities, approval inputs, and handlers are fixed synthetic fixtures.
"""
import json

from audit_projection import audit_record
from request_approval import ApprovalLedger, TARGET
from simulated_dispatch import simulate


def run_demo():
    """Exercise four agents with a host-owned approval ledger and mock handlers."""
    cases = (
        ("executive", "draft", False, True),
        ("atlas", "propose_code", False, True),
        ("sanglung", "research_public_sources", False, True),
        ("technical", "write_feature_branch", True, True),
        ("technical", "write_feature_branch", False, False),
        ("technical", "write_feature_branch", 1, False),
        ("executive", "send", True, False),
        ("atlas", "write_feature_branch", True, False),
        ("sanglung", "read_guest_records", True, False),
        ("technical", "production_deploy", True, False),
    )
    records = []
    for agent, action, approval, expected in cases:
        calls = []

        # Only this in-memory marker represents an executor. It has no side effects.
        def marker():
            calls.append(True)

        kwargs = {}
        if agent == "technical" and action == "write_feature_branch" and approval is True:
            # Host-owned synthetic approval for this exact fixed proposal.
            ledger = ApprovalLedger()
            digest = "a" * 64
            key = ledger.issue(agent, action, TARGET, digest, now=100)
            kwargs = {
                "approval_ledger": ledger,
                "approval_key": key,
                "target": TARGET,
                "digest": digest,
                "now": 101,
            }

        decision = simulate(agent, action, **kwargs)
        if decision["status"] == "simulated":
            marker()
            outcome = {"status": "mock_completed", "mock_called": True}
        else:
            outcome = {"status": "denied", "mock_called": False}

        record = audit_record(outcome)
        if len(calls) != int(expected) or record["outcome"] != (
            "mock_completed" if expected else "denied"
        ) or record["mock_called"] is not expected:
            raise RuntimeError("Offline demonstration failed")
        records.append(record)
    return records


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
