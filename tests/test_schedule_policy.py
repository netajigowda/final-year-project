"""
Unit Tests for SchedulePolicy in Part 28 — Proactive Task Scheduling & Background Automation Engine.
"""

import unittest
from authentication.user_role import UserRole
from automation.scheduled_task import ScheduledTask
from automation.schedule_policy import SchedulePolicy


class TestSchedulePolicy(unittest.TestCase):
    """
    Test suite for SchedulePolicy security enforcement.
    """

    def setUp(self):
        self.policy = SchedulePolicy(max_tasks_per_user=5, min_interval_seconds=10.0)

    def test_01_role_permissions(self):
        ok, _ = self.policy.is_role_allowed(UserRole.OWNER)
        self.assertTrue(ok)

        ok, _ = self.policy.is_role_allowed(UserRole.AUTHORIZED_USER)
        self.assertTrue(ok)

        ok, _ = self.policy.is_role_allowed(UserRole.GUEST)
        self.assertFalse(ok)

        ok, _ = self.policy.is_role_allowed(UserRole.UNKNOWN)
        self.assertFalse(ok)

    def test_02_prohibited_intent_blocked(self):
        task = ScheduledTask(
            task_id="t1",
            name="Dangerous Task",
            target_request="SYSTEM_SHUTDOWN immediately",
            owner_user_id="user_owner",
            delay_seconds=30.0,
        )
        ok, msg = self.policy.validate_task_definition(task, user_active_count=0)
        self.assertFalse(ok)
        self.assertIn("PROHIBITED_INTENT", msg)

    def test_03_min_interval_enforced(self):
        task = ScheduledTask(
            task_id="t2",
            name="Fast Loop",
            target_request="Check status",
            owner_user_id="user_owner",
            delay_seconds=2.0,  # Below 10s min
        )
        ok, msg = self.policy.validate_task_definition(task, user_active_count=0)
        self.assertFalse(ok)
        self.assertIn("MIN_INTERVAL_VIOLATION", msg)

    def test_04_user_task_limit_enforced(self):
        task = ScheduledTask(
            task_id="t3",
            name="Valid Task",
            target_request="Search for tutorials",
            owner_user_id="user_owner",
            delay_seconds=30.0,
        )
        ok, msg = self.policy.validate_task_definition(task, user_active_count=5)  # Max is 5
        self.assertFalse(ok)
        self.assertIn("MAX_TASKS_EXCEEDED", msg)

    def test_05_user_isolation(self):
        task = ScheduledTask(
            task_id="t4",
            name="Owner Task",
            target_request="Owner request",
            owner_user_id="user_owner_1",
        )
        # Auth user cannot access owner_user_1 task
        ok, msg = self.policy.can_user_access_task("user_auth_2", UserRole.AUTHORIZED_USER, task)
        self.assertFalse(ok)
        self.assertIn("USER_ISOLATION_VIOLATION", msg)


if __name__ == "__main__":
    unittest.main()
