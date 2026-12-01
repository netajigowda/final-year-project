"""
Unit tests for AuditEventType Enum (Part 24).
"""

import unittest
from audit.audit_event_type import AuditEventType


class TestAuditEventType(unittest.TestCase):
    """
    Test suite for AuditEventType enum definitions.
    """

    def test_authentication_event_types(self):
        self.assertEqual(AuditEventType.AUTHENTICATION_SUCCESS.value, "AUTHENTICATION_SUCCESS")
        self.assertEqual(AuditEventType.AUTHENTICATION_FAILURE.value, "AUTHENTICATION_FAILURE")
        self.assertEqual(AuditEventType.AUTHENTICATION_EXPIRED.value, "AUTHENTICATION_EXPIRED")
        self.assertEqual(AuditEventType.AUTHENTICATION_REJECTED.value, "AUTHENTICATION_REJECTED")

    def test_authorization_event_types(self):
        self.assertEqual(AuditEventType.AUTHORIZATION_ALLOWED.value, "AUTHORIZATION_ALLOWED")
        self.assertEqual(AuditEventType.AUTHORIZATION_DENIED.value, "AUTHORIZATION_DENIED")

    def test_safety_event_types(self):
        self.assertEqual(AuditEventType.SAFETY_VALIDATION_PASSED.value, "SAFETY_VALIDATION_PASSED")
        self.assertEqual(AuditEventType.SAFETY_VALIDATION_FAILED.value, "SAFETY_VALIDATION_FAILED")
        self.assertEqual(AuditEventType.HIGH_RISK_ACTION_BLOCKED.value, "HIGH_RISK_ACTION_BLOCKED")

    def test_confirmation_event_types(self):
        self.assertEqual(AuditEventType.CONFIRMATION_REQUESTED.value, "CONFIRMATION_REQUESTED")
        self.assertEqual(AuditEventType.CONFIRMATION_APPROVED.value, "CONFIRMATION_APPROVED")
        self.assertEqual(AuditEventType.CONFIRMATION_REJECTED.value, "CONFIRMATION_REJECTED")

    def test_execution_event_types(self):
        self.assertEqual(AuditEventType.TASK_STARTED.value, "TASK_STARTED")
        self.assertEqual(AuditEventType.TASK_COMPLETED.value, "TASK_COMPLETED")
        self.assertEqual(AuditEventType.TASK_FAILED.value, "TASK_FAILED")
        self.assertEqual(AuditEventType.EMERGENCY_STOP.value, "EMERGENCY_STOP")


if __name__ == "__main__":
    unittest.main()
