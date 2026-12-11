"""Offline, host-owned single-use approval prototype and executable tests.

No authentication, persistence, network or real execution. The trusted host
alone may issue approvals and supply monotonic integer seconds. Never expose
this ledger to agents. Restart invalidates outstanding approvals.
"""
from threading import Lock
from uuid import uuid4
from permission_policy import permits

TARGET = "niiiin/kymnoir-projects:feature/kymcore-openclaw-bootstrap"
MAX_TTL = 300


class ApprovalLedger:
    def __init__(self):
        self._records = {}
        self._lock = Lock()

    def issue(self, agent, action, target, digest, now, ttl=60):
        """Host-only issuance; digest binds the exact proposed change."""
        if not self._valid(agent, action, target, digest, now):
            raise ValueError("Invalid approval scope")
        if type(ttl) is not int or not 1 <= ttl <= MAX_TTL:
            raise ValueError("Invalid lifetime")
        with self._lock:
            key = uuid4().hex
            self._records[key] = (agent, action, target, digest, now, now + ttl)
            return key

    def prune_expired(self, now):
        """Host-only cleanup using the same monotonic clock as issuance."""
        if type(now) is not int or now < 0:
            raise ValueError("Invalid cleanup time")
        with self._lock:
            expired = [key for key, record in self._records.items()
                       if now >= record[5]]
            for key in expired:
                del self._records[key]
            return len(expired)

    @staticmethod
    def _valid(agent, action, target, digest, now):
        return (permits(agent, action) and action == "write_feature_branch"
                and type(target) is str and target == TARGET
                and type(digest) is str and len(digest) == 64
                and all(c in "0123456789abcdef" for c in digest)
                and type(now) is int and now >= 0)

    def consume(self, key, agent, action, target, digest, now):
        """Atomically consume matching approval before any simulated action."""
        if type(key) is not str or not self._valid(agent, action, target, digest, now):
            return False
        with self._lock:
            record = self._records.get(key)
            if record is None:
                return False
            if now >= record[5]:
                del self._records[key]
                return False
            if record[:4] != (agent, action, target, digest) or now < record[4]:
                return False
            del self._records[key]
            return True
