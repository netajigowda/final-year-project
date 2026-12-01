"""
Unit tests for ConfirmationState Enum (Part 18).
"""

import unittest
from confirmation.confirmation_state import ConfirmationState


class TestConfirmationState(unittest.TestCase):
    """
    Test suite for ConfirmationState.
    """

    def test_confirmation_state_values(self):
        self.assertEqual(ConfirmationState.NONE.value, "NONE")
        self.assertEqual(ConfirmationState.PENDING.value, "PENDING")
        self.assertEqual(ConfirmationState.APPROVED.value, "APPROVED")
        self.assertEqual(ConfirmationState.REJECTED.value, "REJECTED")
        self.assertEqual(ConfirmationState.EXPIRED.value, "EXPIRED")
        self.assertEqual(ConfirmationState.CANCELLED.value, "CANCELLED")
        self.assertEqual(ConfirmationState.INVALID.value, "INVALID")

    def test_confirmation_state_str(self):
        self.assertEqual(str(ConfirmationState.APPROVED), "APPROVED")
        self.assertEqual(str(ConfirmationState.REJECTED), "REJECTED")


if __name__ == "__main__":
    unittest.main()
