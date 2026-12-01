"""
Unit test suite for AuthorizationManager (Part 17).
Verifies role-based authorization rules across OWNER, AUTHORIZED_USER, GUEST, and UNKNOWN users.
"""

import ast
import inspect
import sys
import unittest
from assistant.assistant_intent import AssistantIntent
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole


class TestAuthorizationManager(unittest.TestCase):
    """
    Test suite for AuthorizationManager.
    """

    def setUp(self):
        self.authz = AuthorizationManager()
        self.owner = User(user_id="u1", display_name="Owner", role=UserRole.OWNER)
        self.authorized_user = User(user_id="u2", display_name="Guide", role=UserRole.AUTHORIZED_USER)
        self.guest = User(user_id="u3", display_name="Guest", role=UserRole.GUEST)
        self.unknown_user = User(user_id="u4", display_name="Unknown", role=UserRole.UNKNOWN)

    def test_none_user_authorization(self):
        ok, reason = self.authz.is_authorized(None, AssistantIntent.SEARCH)
        self.assertFalse(ok)
        self.assertIn("REJECTED", reason)

    def test_unknown_user_authorization(self):
        ok, reason = self.authz.is_authorized(self.unknown_user, AssistantIntent.SEARCH)
        self.assertFalse(ok)
        self.assertIn("REJECTED", reason)

    def test_guest_user_authorization(self):
        # Permitted GUEST intent
        ok_search, _ = self.authz.is_authorized(self.guest, AssistantIntent.SEARCH)
        self.assertTrue(ok_search)

        ok_scroll, _ = self.authz.is_authorized(self.guest, AssistantIntent.SCROLL_DOWN)
        self.assertTrue(ok_scroll)

        # Restricted GUEST intent
        ok_open, reason_open = self.authz.is_authorized(self.guest, AssistantIntent.OPEN_APPLICATION)
        self.assertFalse(ok_open)
        self.assertIn("restricted", reason_open.lower())

        ok_shut, _ = self.authz.is_authorized(self.guest, AssistantIntent.SYSTEM_SHUTDOWN)
        self.assertFalse(ok_shut)

    def test_authorized_user_authorization(self):
        # Permitted standard intents
        ok_open, _ = self.authz.is_authorized(self.authorized_user, AssistantIntent.OPEN_APPLICATION)
        self.assertTrue(ok_open)

        ok_download, _ = self.authz.is_authorized(self.authorized_user, AssistantIntent.DOWNLOAD)
        self.assertTrue(ok_download)

        # Restricted administrative intent
        ok_reg, reason_reg = self.authz.is_authorized(self.authorized_user, "REGISTER_USER")
        self.assertFalse(ok_reg)
        self.assertIn("administrative", reason_reg.lower())

    def test_owner_user_authorization(self):
        ok_open, _ = self.authz.is_authorized(self.owner, AssistantIntent.OPEN_APPLICATION)
        self.assertTrue(ok_open)

        ok_reg, _ = self.authz.is_authorized(self.owner, "REGISTER_USER")
        self.assertTrue(ok_reg)

        ok_shut, _ = self.authz.is_authorized(self.owner, AssistantIntent.SYSTEM_SHUTDOWN)
        self.assertTrue(ok_shut)

    def test_plan_authorization_checking(self):
        # Plan with safe step
        p_safe = TaskPlan(plan_id="p1")
        p_safe.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SEARCH.value, parameters={"query": "python"}))
        ok_g, _ = self.authz.is_authorized(self.guest, AssistantIntent.SEARCH, p_safe)
        self.assertTrue(ok_g)

        # Plan with restricted step for GUEST
        p_rest = TaskPlan(plan_id="p2")
        p_rest.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target="Chrome"))
        ok_g_rest, _ = self.authz.is_authorized(self.guest, AssistantIntent.OPEN_APPLICATION, p_rest)
        self.assertFalse(ok_g_rest)

    def test_forbidden_imports_in_authentication_package(self):
        import authentication.authentication_manager
        import authentication.authorization_manager
        import authentication.identity_provider

        forbidden = {"pyautogui", "subprocess", "webbrowser"}
        modules = [
            authentication.authentication_manager,
            authentication.authorization_manager,
            authentication.identity_provider,
        ]
        for mod in modules:
            source = inspect.getsource(mod)
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split('.')[0], forbidden)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.assertNotIn(node.module.split('.')[0], forbidden)


if __name__ == "__main__":
    unittest.main()
