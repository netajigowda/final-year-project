"""
Unit tests for User Data Model (Part 17).
"""

import unittest
from authentication.user import User
from authentication.user_role import UserRole


class TestUser(unittest.TestCase):
    """
    Test suite for User dataclass.
    """

    def test_user_initialization(self):
        user = User(user_id="u001", display_name="Alice", role=UserRole.OWNER)
        self.assertEqual(user.user_id, "u001")
        self.assertEqual(user.display_name, "Alice")
        self.assertEqual(user.role, UserRole.OWNER)
        self.assertTrue(user.is_active)

    def test_user_string_role_coercion(self):
        user = User(user_id="u002", display_name="Bob", role="AUTHORIZED_USER")
        self.assertEqual(user.role, UserRole.AUTHORIZED_USER)

        user_invalid = User(user_id="u003", display_name="Charlie", role="INVALID_ROLE")
        self.assertEqual(user_invalid.role, UserRole.UNKNOWN)

    def test_user_to_dict_and_from_dict(self):
        user = User(
            user_id="u004",
            display_name="Diana",
            role=UserRole.AUTHORIZED_USER,
            is_active=True,
            metadata={"department": "Engineering"}
        )
        data = user.to_dict()
        self.assertEqual(data["user_id"], "u004")
        self.assertEqual(data["role"], "AUTHORIZED_USER")
        self.assertEqual(data["metadata"]["department"], "Engineering")

        reconstructed = User.from_dict(data)
        self.assertEqual(reconstructed.user_id, user.user_id)
        self.assertEqual(reconstructed.display_name, user.display_name)
        self.assertEqual(reconstructed.role, user.role)
        self.assertEqual(reconstructed.metadata["department"], "Engineering")


if __name__ == "__main__":
    unittest.main()
