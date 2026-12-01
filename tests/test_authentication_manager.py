"""
Unit test suite for AuthenticationManager (Part 17).
Tests multi-user management, owner permissions, fail-closed security, lock/unlock flows, and confidence filtering.
"""

import time
import unittest
from authentication.authentication_manager import AuthenticationManager
from authentication.authentication_state import AuthenticationState
from authentication.user_role import UserRole


class TestAuthenticationManager(unittest.TestCase):
    """
    Test suite for AuthenticationManager.
    """

    def setUp(self):
        self.auth_mgr = AuthenticationManager(min_confidence=0.70)
        # Register owner
        self.auth_mgr.register_owner("owner_1", "Owner User", {"token": "owner_secret"})
        # Authenticate owner
        self.auth_mgr.authenticate({"user_id": "owner_1", "token": "owner_secret", "simulated_confidence": 0.95})

    def test_owner_registration(self):
        self.assertTrue(self.auth_mgr.is_authenticated())
        cur = self.auth_mgr.get_current_user()
        self.assertIsNotNone(cur)
        self.assertEqual(cur.user_id, "owner_1")
        self.assertEqual(cur.role, UserRole.OWNER)

    def test_owner_registers_authorized_user(self):
        ok, msg = self.auth_mgr.register_user("guide_1", "Guide User", UserRole.AUTHORIZED_USER, {"token": "guide_secret"})
        self.assertTrue(ok)
        user = self.auth_mgr.get_user("guide_1")
        self.assertIsNotNone(user)
        self.assertEqual(user.role, UserRole.AUTHORIZED_USER)

    def test_non_owner_cannot_register_user(self):
        # Register and authenticate guide
        self.auth_mgr.register_user("guide_1", "Guide User", UserRole.AUTHORIZED_USER, {"token": "guide_secret"})
        self.auth_mgr.authenticate({"user_id": "guide_1", "token": "guide_secret", "simulated_confidence": 0.90})
        self.assertEqual(self.auth_mgr.get_current_user().role, UserRole.AUTHORIZED_USER)

        # Attempt to register new user as guide (non-owner)
        ok, msg = self.auth_mgr.register_user("user_3", "User Three", UserRole.AUTHORIZED_USER, {"token": "t3"})
        self.assertFalse(ok)
        self.assertIn("Only an authenticated OWNER", msg)

    def test_authentication_success(self):
        self.auth_mgr.register_user("guide_1", "Guide User", UserRole.AUTHORIZED_USER, {"token": "guide_secret"})
        self.auth_mgr.logout()
        self.assertFalse(self.auth_mgr.is_authenticated())

        res = self.auth_mgr.authenticate({"user_id": "guide_1", "token": "guide_secret", "simulated_confidence": 0.88})
        self.assertTrue(res.success)
        self.assertEqual(res.state, "AUTHENTICATED")
        self.assertEqual(res.user_id, "guide_1")
        self.assertEqual(res.role, "AUTHORIZED_USER")
        self.assertTrue(self.auth_mgr.is_authenticated())

    def test_low_confidence_rejection(self):
        self.auth_mgr.register_user("guide_1", "Guide User", UserRole.AUTHORIZED_USER, {"token": "guide_secret"})
        self.auth_mgr.logout()

        # Low confidence input (0.50 < 0.70 threshold)
        res = self.auth_mgr.authenticate({"user_id": "guide_1", "token": "guide_secret", "simulated_confidence": 0.50})
        self.assertFalse(res.success)
        self.assertEqual(res.state, "REJECTED")
        self.assertFalse(self.auth_mgr.is_authenticated())

    def test_unknown_user_authentication_failure(self):
        res = self.auth_mgr.authenticate({"user_id": "unknown_99", "token": "invalid"})
        self.assertFalse(res.success)
        self.assertEqual(res.state, "REJECTED")
        self.assertFalse(self.auth_mgr.is_authenticated())

    def test_disabled_user_authentication_failure(self):
        self.auth_mgr.register_user("guide_1", "Guide User", UserRole.AUTHORIZED_USER, {"token": "guide_secret"})
        ok, msg = self.auth_mgr.disable_user("guide_1")
        self.assertTrue(ok)

        res = self.auth_mgr.authenticate({"user_id": "guide_1", "token": "guide_secret", "simulated_confidence": 0.95})
        self.assertFalse(res.success)
        self.assertEqual(res.state, "REJECTED")
        self.assertIn("disabled", res.reason.lower())

    def test_lock_and_unlock_flow(self):
        self.assertTrue(self.auth_mgr.is_authenticated())
        self.auth_mgr.lock()
        self.assertEqual(self.auth_mgr.state, AuthenticationState.LOCKED)
        self.assertFalse(self.auth_mgr.is_authenticated())

        ok, msg = self.auth_mgr.unlock("owner_1")
        self.assertTrue(ok)
        self.assertTrue(self.auth_mgr.is_authenticated())

    def test_session_timeout_expiry(self):
        short_mgr = AuthenticationManager(min_confidence=0.70, session_timeout_seconds=0.1)
        short_mgr.register_owner("o1", "Owner", {"token": "tok"})
        short_mgr.authenticate({"user_id": "o1", "token": "tok", "simulated_confidence": 0.95})
        self.assertTrue(short_mgr.is_authenticated())

        time.sleep(0.15)
        self.assertEqual(short_mgr.state, AuthenticationState.EXPIRED)
        self.assertFalse(short_mgr.is_authenticated())


if __name__ == "__main__":
    unittest.main()
