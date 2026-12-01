"""
Unit tests for AuditLogger Facade & Metadata Sanitization (Part 24).
"""

import tempfile
import unittest
from pathlib import Path

from audit.audit_event_type import AuditEventType
from audit.audit_logger import AuditLogger
from audit.audit_severity import AuditSeverity
from audit.audit_store import AuditStore


class TestAuditLogger(unittest.TestCase):
    """
    Test suite for AuditLogger facade and sanitization routines.
    """

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.log_file = Path(self.tmp_dir.name) / "audit_logger.jsonl"
        self.store = AuditStore(log_file_path=self.log_file)
        self.logger = AuditLogger(store=self.store)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_log_event(self):
        res = self.logger.log_event(
            event_type=AuditEventType.AUTHENTICATION_SUCCESS,
            severity=AuditSeverity.INFO,
            user_id="user_owner",
            message="User logged in",
        )
        self.assertTrue(res.success)
        self.assertIsNotNone(res.event_id)

        events = self.store.read_all_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].user_id, "user_owner")

    def test_metadata_sanitization(self):
        sensitive_meta = {
            "password": "SecretPassword123",
            "token": "bearer_abc123",
            "vector_data": [0.1, 0.2, 0.3] * 20,
            "normal_param": "safe_value",
        }
        clean_meta = self.logger.sanitize_metadata(sensitive_meta)

        self.assertEqual(clean_meta["password"], "[REDACTED_SENSITIVE_DATA]")
        self.assertEqual(clean_meta["token"], "[REDACTED_SENSITIVE_DATA]")
        self.assertEqual(clean_meta["vector_data"], "[REDACTED_NUMERICAL_VECTOR]")
        self.assertEqual(clean_meta["normal_param"], "safe_value")

    def test_message_sanitization(self):
        msg = "Authentication failed for user with password=SecretKey123"
        clean_msg = self.logger.sanitize_message(msg)
        self.assertNotIn("SecretKey123", clean_msg)
        self.assertIn("REDACTED", clean_msg)


if __name__ == "__main__":
    unittest.main()
