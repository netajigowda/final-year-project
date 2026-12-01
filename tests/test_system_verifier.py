"""
Unit tests for SystemVerifier results checking and privacy bounds (Part 23).
"""

import unittest
from system.system_result import SystemResult
from system.system_verifier import SystemVerifier


class TestSystemVerifier(unittest.TestCase):
    """
    Test suite for SystemVerifier verification logic.
    """

    def setUp(self):
        self.verifier = SystemVerifier()

    def test_1_valid_cpu_usage_verified(self):
        res = SystemResult(success=True, operation="CPU_USAGE", value=45.2, unit="%")
        ok, msg = self.verifier.verify_result(res)
        self.assertTrue(ok)

    def test_2_invalid_cpu_usage_out_of_bounds_rejected(self):
        res = SystemResult(success=True, operation="CPU_USAGE", value=150.0, unit="%")
        ok, msg = self.verifier.verify_result(res)
        self.assertFalse(ok)
        self.assertIn("out of range", msg)

    def test_3_privacy_leak_rejected(self):
        res = SystemResult(
            success=True,
            operation="GET_USER",
            value="User profile data",
            message="Contains wifi_key: secret123",
        )
        ok, msg = self.verifier.verify_result(res)
        self.assertFalse(ok)
        self.assertIn("PRIVACY_VIOLATION", msg)


if __name__ == "__main__":
    unittest.main()
