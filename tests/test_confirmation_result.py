"""
Unit tests for ConfirmationResult Model (Part 18).
"""

import unittest
from confirmation.confirmation_result import ConfirmationResult
from confirmation.confirmation_state import ConfirmationState


class TestConfirmationResult(unittest.TestCase):
    """
    Test suite for ConfirmationResult.
    """

    def test_default_initialization(self):
        res = ConfirmationResult()
        self.assertFalse(res.success)
        self.assertEqual(res.state, "NONE")
        self.assertFalse(res.requires_confirmation)
        self.assertIsNone(res.confirmation_id)

    def test_to_dict_conversion(self):
        res = ConfirmationResult(
            success=True,
            state=ConfirmationState.APPROVED.value,
            confirmation_id="c1",
            plan_id="p1",
            plan_fingerprint="hash123",
            user_id="u1",
            requires_confirmation=True,
            summary="Approved action",
            reason="User confirmed"
        )
        data = res.to_dict()
        self.assertTrue(data["success"])
        self.assertEqual(data["state"], "APPROVED")
        self.assertEqual(data["confirmation_id"], "c1")
        self.assertEqual(data["user_id"], "u1")


if __name__ == "__main__":
    unittest.main()
