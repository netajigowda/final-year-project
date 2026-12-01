"""
Unit tests for AuthenticationState Enum (Part 17).
"""

import unittest
from authentication.authentication_state import AuthenticationState


class TestAuthenticationState(unittest.TestCase):
    """
    Test suite for AuthenticationState.
    """

    def test_authentication_state_values(self):
        self.assertEqual(AuthenticationState.LOCKED.value, "LOCKED")
        self.assertEqual(AuthenticationState.AUTHENTICATING.value, "AUTHENTICATING")
        self.assertEqual(AuthenticationState.AUTHENTICATED.value, "AUTHENTICATED")
        self.assertEqual(AuthenticationState.REJECTED.value, "REJECTED")
        self.assertEqual(AuthenticationState.EXPIRED.value, "EXPIRED")
        self.assertEqual(AuthenticationState.ERROR.value, "ERROR")

    def test_authentication_state_str(self):
        self.assertEqual(str(AuthenticationState.LOCKED), "LOCKED")
        self.assertEqual(str(AuthenticationState.AUTHENTICATED), "AUTHENTICATED")


if __name__ == "__main__":
    unittest.main()
