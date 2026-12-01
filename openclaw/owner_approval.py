"""Offline approval decision prototype, not authentication or runtime enforcement.

The trusted host must supply approval state; never accept it from agent output.
Only the exact boolean True is accepted. No real tools are invoked.
"""
from permission_policy import permits


def approved_for_simulation(agent_id, action, owner_approved=False):
    """Approval is necessary for simulated writes, never sufficient for denial."""
    if not permits(agent_id, action):
        return False
    if action == "write_feature_branch":
        return owner_approved is True
    return True
