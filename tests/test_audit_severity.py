"""
Unit tests for AuditSeverity Enum (Part 24).
"""

import unittest
from audit.audit_severity import AuditSeverity


class TestAuditSeverity(unittest.TestCase):
    """
    Test suite for AuditSeverity enum definitions and weights.
    """

    def test_severity_values(self):
        self.assertEqual(AuditSeverity.INFO.value, "INFO")
        self.assertEqual(AuditSeverity.WARNING.value, "WARNING")
        self.assertEqual(AuditSeverity.HIGH.value, "HIGH")
        self.assertEqual(AuditSeverity.CRITICAL.value, "CRITICAL")

    def test_severity_weights(self):
        self.assertLess(AuditSeverity.INFO.level_weight, AuditSeverity.WARNING.level_weight)
        self.assertLess(AuditSeverity.WARNING.level_weight, AuditSeverity.HIGH.level_weight)
        self.assertLess(AuditSeverity.HIGH.level_weight, AuditSeverity.CRITICAL.level_weight)


if __name__ == "__main__":
    unittest.main()
