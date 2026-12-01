"""
Unit tests for AuthenticationResult Model (Part 17).
"""

import unittest
from authentication.authentication_result import AuthenticationResult
from authentication.authentication_state import AuthenticationState
from authentication.user_role import UserRole


class TestAuthenticationResult(unittest.TestCase):
    """
    Test suite for AuthenticationResult.
    """

    def test_default_initialization(self):
        res = AuthenticationResult()
        self.assertFalse(res.success)
        self.assertEqual(res.state, "LOCKED")
        self.assertIsNone(res.user_id)
        self.assertEqual(res.role, "UNKNOWN")
        self.assertEqual(res.confidence, 0.0)

    def test_to_dict_conversion(self):
        res = AuthenticationResult(
            success=True,
            state=AuthenticationState.AUTHENTICATED.value,
            user_id="u001",
            display_name="Owner",
            role=UserRole.OWNER.value,
            confidence=0.98,
            reason="Token match"
        )
        data = res.to_dict()
        self.assertTrue(data["success"])
        self.assertEqual(data["state"], "AUTHENTICATED")
        self.assertEqual(data["user_id"], "u001")
        self.assertEqual(data["role"], "OWNER")
        self.assertEqual(data["confidence"], 0.98)


if __name__ == "__main__":
    unittest.main()
