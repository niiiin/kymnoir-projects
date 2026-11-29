"""Deterministic offline demo; no real tools, credentials, or network.

Run: python openclaw/offline_demo.py
All identities and actions are fixed synthetic fixtures, not authenticated users.
"""
import json

from audit_projection import audit_record
from simulated_dispatch import simulate


def run_demo():
    """Exercise four agents with fixed synthetic handlers and redacted outcomes."""
    cases = (
        ("executive", "draft", True),
        ("atlas", "propose_code", True),
        ("sanglung", "research_public_sources", True),
        ("technical", "write_feature_branch", True),
        ("executive", "send", False),
        ("atlas", "write_feature_branch", False),
        ("sanglung", "read_guest_records", False),
        ("technical", "production_deploy", False),
    )
    records = []
    for agent, action, expected in cases:
        calls = []
        # The only handler is an in-memory marker, never a real tool.
        def marker():
            calls.append(True)

        if simulate(agent, action)["status"] == "simulated":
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
