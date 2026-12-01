"""
Unit tests for AuditStore JSON Lines Storage & Hash Chaining (Part 24).
"""

import json
import tempfile
import unittest
from pathlib import Path

from audit.audit_event import AuditEvent
from audit.audit_store import GENESIS_HASH, AuditStore


class TestAuditStore(unittest.TestCase):
    """
    Test suite for AuditStore append, read, and chain integrity verification.
    """

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.log_file = Path(self.tmp_dir.name) / "audit_test.jsonl"
        self.store = AuditStore(log_file_path=self.log_file)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_append_and_read_events(self):
        evt1 = AuditEvent(event_type="AUTHENTICATION_SUCCESS", user_id="u1", message="Login 1")
        ok1, logged1 = self.store.append_event(evt1)
        self.assertTrue(ok1)
        self.assertEqual(logged1.prev_hash, GENESIS_HASH)

        evt2 = AuditEvent(event_type="ACTION_EXECUTED", user_id="u1", message="Action 2")
        ok2, logged2 = self.store.append_event(evt2)
        self.assertTrue(ok2)
        self.assertEqual(logged2.prev_hash, logged1.hash)

        events = self.store.read_all_events()
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].event_id, logged1.event_id)
        self.assertEqual(events[1].event_id, logged2.event_id)

    def test_chain_integrity_verification(self):
        evt1 = AuditEvent(event_type="AUTH_SUCCESS", user_id="u1")
        evt2 = AuditEvent(event_type="ACTION_EXEC", user_id="u1")
        self.store.append_event(evt1)
        self.store.append_event(evt2)

        is_valid, count, tampered_id = self.store.verify_chain_integrity()
        self.assertTrue(is_valid)
        self.assertEqual(count, 2)
        self.assertIsNone(tampered_id)

    def test_detect_tampered_record(self):
        evt1 = AuditEvent(event_type="AUTH_SUCCESS", user_id="u1")
        evt2 = AuditEvent(event_type="ACTION_EXEC", user_id="u1")
        self.store.append_event(evt1)
        self.store.append_event(evt2)

        # Modify line 1 in file manually (tampering)
        lines = []
        with open(self.log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        data0 = json.loads(lines[0])
        data0["user_id"] = "hacker"  # Tamper!
        lines[0] = json.dumps(data0) + "\n"

        with open(self.log_file, "w", encoding="utf-8") as f:
            f.writelines(lines)

        # Re-initialize store and check integrity
        new_store = AuditStore(log_file_path=self.log_file)
        is_valid, count, tampered_id = new_store.verify_chain_integrity()
        self.assertFalse(is_valid)
        self.assertIsNotNone(tampered_id)


if __name__ == "__main__":
    unittest.main()
