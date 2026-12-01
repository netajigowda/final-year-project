"""
Unit tests for AuditQuery Filtering & Read-Only Searches (Part 24).
"""

import tempfile
import unittest
from pathlib import Path

from audit.audit_event import AuditEvent
from audit.audit_event_type import AuditEventType
from audit.audit_query import AuditQuery
from audit.audit_severity import AuditSeverity
from audit.audit_store import AuditStore


class TestAuditQuery(unittest.TestCase):
    """
    Test suite for AuditQuery filtering parameters.
    """

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.log_file = Path(self.tmp_dir.name) / "audit_query.jsonl"
        self.store = AuditStore(log_file_path=self.log_file)
        self.query = AuditQuery(store=self.store)

        # Populate events
        self.store.append_event(AuditEvent(event_type="AUTHENTICATION_SUCCESS", severity="INFO", user_id="u1", task_id="t1"))
        self.store.append_event(AuditEvent(event_type="AUTHORIZATION_DENIED", severity="WARNING", user_id="u2", task_id="t2"))
        self.store.append_event(AuditEvent(event_type="EMERGENCY_STOP", severity="CRITICAL", user_id="u1", task_id="t3"))

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_query_by_user_id(self):
        res = self.query.query_events(user_id="u1")
        self.assertTrue(res.success)
        self.assertEqual(res.returned_events, 2)

    def test_query_by_event_type(self):
        res = self.query.query_events(event_type=AuditEventType.AUTHORIZATION_DENIED)
        self.assertTrue(res.success)
        self.assertEqual(res.returned_events, 1)
        self.assertEqual(res.events[0].user_id, "u2")

    def test_query_by_severity(self):
        res = self.query.query_events(severity=AuditSeverity.CRITICAL)
        self.assertTrue(res.success)
        self.assertEqual(res.returned_events, 1)
        self.assertEqual(res.events[0].event_type, "EMERGENCY_STOP")

    def test_query_recent_security_events(self):
        res = self.query.query_recent_security_events()
        self.assertTrue(res.success)
        # AUTHORIZATION_DENIED (WARNING/DENIED) and EMERGENCY_STOP (CRITICAL)
        self.assertGreaterEqual(res.returned_events, 2)


if __name__ == "__main__":
    unittest.main()
