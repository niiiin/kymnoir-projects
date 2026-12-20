"""Offline dispatch simulation with host-owned approval enforcement.

No real tools, I/O, credentials or runtime hooks are used. Identity must come
from a trusted caller, never from a model-generated payload. A feature-branch
write simulation requires a matching single-use host approval.
"""
from permission_policy import permits
from request_approval import ApprovalLedger


def simulate(
    agent_id,
    action,
    *,
    approval_ledger=None,
    approval_key=None,
    target=None,
    digest=None,
    now=None,
):
    """Return a synthetic decision; never execute the requested action."""
    if not permits(agent_id, action):
        return {"status": "denied", "executed": False}

    if action == "write_feature_branch":
        if not isinstance(approval_ledger, ApprovalLedger):
            return {"status": "denied", "executed": False}
        if not approval_ledger.consume(
            approval_key, agent_id, action, target, digest, now
        ):
            return {"status": "denied", "executed": False}

    return {"status": "simulated", "executed": False, "action": action}
