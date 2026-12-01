"""
Unit tests for AuditEvent Dataclass & SHA-256 Hash Chaining (Part 24).
"""

import unittest
from audit.audit_event import AuditEvent
from audit.audit_event_type import AuditEventType
from audit.audit_severity import AuditSeverity


class TestAuditEvent(unittest.TestCase):
    """
    Test suite for AuditEvent object creation, hashing, and serialization.
    """

    def test_audit_event_creation_and_hash(self):
        evt = AuditEvent(
            event_type=AuditEventType.AUTHENTICATION_SUCCESS.value,
            severity=AuditSeverity.INFO.value,
            user_id="user_001",
            message="User authenticated",
            prev_hash="GENESIS",
        )
        self.assertTrue(evt.event_id.startswith("evt_"))
        self.assertIsNotNone(evt.hash)
        self.assertEqual(len(evt.hash), 64)  # SHA-256 length
        self.assertTrue(evt.verify_integrity("GENESIS"))

    def test_audit_event_serialization(self):
        evt = AuditEvent(
            event_type=AuditEventType.AUTHORIZATION_DENIED.value,
            severity=AuditSeverity.WARNING.value,
            user_id="user_guest",
            intent="SYSTEM_SHUTDOWN",
            success=False,
            message="Guest rejected",
        )
        d = evt.to_dict()
        self.assertEqual(d["event_type"], "AUTHORIZATION_DENIED")
        self.assertEqual(d["user_id"], "user_guest")

        reconstructed = AuditEvent.from_dict(d)
        self.assertEqual(reconstructed.event_id, evt.event_id)
        self.assertEqual(reconstructed.hash, evt.hash)

    def test_hash_tamper_detection(self):
        evt = AuditEvent(
            event_type=AuditEventType.ACTION_EXECUTED.value,
            user_id="user_001",
            intent="OPEN_APPLICATION",
            prev_hash="PREV_HASH_123",
        )
        self.assertTrue(evt.verify_integrity("PREV_HASH_123"))

        # Alter payload
        evt.intent = "DELETE_FILE"
        self.assertFalse(evt.verify_integrity("PREV_HASH_123"))


if __name__ == "__main__":
    unittest.main()
