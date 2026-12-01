"""
Unit tests for UserRole Enum (Part 17).
"""

import unittest
from authentication.user_role import UserRole


class TestUserRole(unittest.TestCase):
    """
    Test suite for UserRole.
    """

    def test_user_role_enum_values(self):
        self.assertEqual(UserRole.OWNER.value, "OWNER")
        self.assertEqual(UserRole.AUTHORIZED_USER.value, "AUTHORIZED_USER")
        self.assertEqual(UserRole.GUEST.value, "GUEST")
        self.assertEqual(UserRole.UNKNOWN.value, "UNKNOWN")

    def test_user_role_properties(self):
        self.assertTrue(UserRole.OWNER.is_owner)
        self.assertTrue(UserRole.OWNER.is_authorized_user)

        self.assertFalse(UserRole.AUTHORIZED_USER.is_owner)
        self.assertTrue(UserRole.AUTHORIZED_USER.is_authorized_user)

        self.assertTrue(UserRole.GUEST.is_guest)
        self.assertFalse(UserRole.GUEST.is_authorized_user)

        self.assertTrue(UserRole.UNKNOWN.is_unknown)
        self.assertFalse(UserRole.UNKNOWN.is_authorized_user)

    def test_user_role_str(self):
        self.assertEqual(str(UserRole.OWNER), "OWNER")
        self.assertEqual(str(UserRole.AUTHORIZED_USER), "AUTHORIZED_USER")


if __name__ == "__main__":
    unittest.main()
