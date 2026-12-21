"""Offline regression tests for host-owned scoped approvals."""
import sys
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from request_approval import ApprovalLedger, TARGET

SCOPE = ("technical", "write_feature_branch", TARGET, "a" * 64)


class RequestApprovalTests(unittest.TestCase):
    def setUp(self):
        self.ledger = ApprovalLedger()

    def test_single_use(self):
        key = self.ledger.issue(*SCOPE, now=100)
        self.assertTrue(self.ledger.consume(key, *SCOPE, now=101))
        self.assertFalse(self.ledger.consume(key, *SCOPE, now=101))

    def test_expiration_boundary(self):
        key = self.ledger.issue(*SCOPE, now=100, ttl=2)
        self.assertFalse(self.ledger.consume(key, *SCOPE, now=102))
        self.assertFalse(self.ledger.consume(key, *SCOPE, now=101))

    def test_mismatch_does_not_authorize_or_consume(self):
        key = self.ledger.issue(*SCOPE, now=100)
        for scope in (
            ("atlas", *SCOPE[1:]),
            (SCOPE[0], "production_deploy", *SCOPE[2:]),
            (*SCOPE[:2], "niiiin/kymnoir-projects:main", SCOPE[3]),
            (*SCOPE[:3], "b" * 64),
        ):
            with self.subTest(scope=scope):
                self.assertFalse(self.ledger.consume(key, *scope, now=101))
        self.assertFalse(self.ledger.consume(key, *SCOPE, now=99))
        self.assertTrue(self.ledger.consume(key, *SCOPE, now=101))

    def test_invalid_issuance(self):
        for ttl in (0, 301, True, 1.5):
            with self.subTest(ttl=ttl), self.assertRaises(ValueError):
                self.ledger.issue(*SCOPE, now=100, ttl=ttl)
        for scope in (
            ("atlas", *SCOPE[1:]),
            (*SCOPE[:3], "A" * 64),
            (*SCOPE[:3], "a" * 63),
            (SCOPE[0], "production_deploy", *SCOPE[2:]),
        ):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                self.ledger.issue(*scope, now=100)

    def test_concurrent_consumption(self):
        key = self.ledger.issue(*SCOPE, now=100)
        def consume(_):
            return self.ledger.consume(key, *SCOPE, now=101)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(consume, range(32)))
        self.assertEqual(sum(results), 1)

    def test_prune_expired_preserves_live_approvals(self):
        expired = self.ledger.issue(*SCOPE, now=100, ttl=2)
        live = self.ledger.issue(*SCOPE, now=100, ttl=3)
        self.assertEqual(self.ledger.prune_expired(101), 0)
        self.assertEqual(self.ledger.prune_expired(102), 1)
        self.assertEqual(self.ledger.prune_expired(102), 0)
        self.assertFalse(self.ledger.consume(expired, *SCOPE, now=101))
        self.assertTrue(self.ledger.consume(live, *SCOPE, now=102))

    def test_prune_rejects_invalid_clock(self):
        key = self.ledger.issue(*SCOPE, now=100)
        for now in (-1, True, 100.5, "100", None):
            with self.subTest(now=now), self.assertRaises(ValueError):
                self.ledger.prune_expired(now)
        self.assertTrue(self.ledger.consume(key, *SCOPE, now=101))

    def test_consume_rejects_invalid_clock_without_consuming_valid_approval(self):
        key = self.ledger.issue(*SCOPE, now=100)
        for now in (-1, True, 100.5, "101", None):
            with self.subTest(now=now):
                self.assertFalse(self.ledger.consume(key, *SCOPE, now=now))
        self.assertTrue(self.ledger.consume(key, *SCOPE, now=101))

    def test_consume_rejects_malformed_approval_keys(self):
        for key in (None, 1, "", "not-a-real-key"):
            with self.subTest(key=key):
                self.assertFalse(self.ledger.consume(key, *SCOPE, now=101))


    def test_malformed_keys_do_not_consume_valid_approval(self):
        key = self.ledger.issue(*SCOPE, now=100)
        for malformed in (None, 1, "", "not-a-real-key"):
            with self.subTest(key=malformed):
                self.assertFalse(
                    self.ledger.consume(malformed, *SCOPE, now=101)
                )
        self.assertTrue(self.ledger.consume(key, *SCOPE, now=101))

    def test_restart_invalidates_approval(self):
        key = self.ledger.issue(*SCOPE, now=100)
        self.assertFalse(ApprovalLedger().consume(key, *SCOPE, now=101))


if __name__ == "__main__":
    unittest.main()
