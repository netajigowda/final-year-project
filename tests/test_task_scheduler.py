"""
Unit Tests for TaskScheduler in Part 28 — Proactive Task Scheduling & Background Automation Engine.
"""

import os
import tempfile
import unittest
from authentication.user_role import UserRole
from automation.schedule_store import ScheduleStore
from automation.task_scheduler import TaskScheduler


class TestTaskScheduler(unittest.TestCase):
    """
    Test suite for TaskScheduler orchestration and trigger evaluation.
    """

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.storage_file = os.path.join(self.temp_dir, "test_scheduler_tasks.json")
        self.store = ScheduleStore(storage_file=self.storage_file)
        self.scheduler = TaskScheduler(store=self.store)

    def tearDown(self):
        if os.path.exists(self.temp_dir):
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_01_schedule_task_success(self):
        res = self.scheduler.schedule_task(
            target_request="Search for python tutorials",
            owner_user_id="user_owner_1",
            user_role=UserRole.OWNER,
            name="Python Search Schedule",
            delay_seconds=20.0,
        )
        self.assertTrue(res.success)
        self.assertIsNotNone(res.task_id)
        self.assertEqual(res.task.name, "Python Search Schedule")

    def test_02_schedule_task_role_restriction(self):
        res = self.scheduler.schedule_task(
            target_request="Search for python tutorials",
            owner_user_id="user_guest_1",
            user_role=UserRole.GUEST,
        )
        self.assertFalse(res.success)
        self.assertEqual(res.error, "ROLE_RESTRICTION")

    def test_03_cancel_scheduled_task(self):
        res = self.scheduler.schedule_task(
            target_request="Check system status",
            owner_user_id="user_owner_1",
            user_role=UserRole.OWNER,
            delay_seconds=30.0,
        )
        task_id = res.task_id

        cancel_res = self.scheduler.cancel_task(task_id, user_id="user_owner_1", user_role=UserRole.OWNER)
        self.assertTrue(cancel_res.success)

        task = self.store.get_task(task_id)
        self.assertFalse(task.enabled)

    def test_04_evaluate_due_tasks(self):
        res = self.scheduler.schedule_task(
            target_request="Check status",
            owner_user_id="user_owner_1",
            user_role=UserRole.OWNER,
            delay_seconds=10.0,
        )
        task = self.store.get_task(res.task_id)
        task.next_run_at = 500.0
        self.store.save_task(task)

        trig_results = self.scheduler.evaluate_and_trigger_due_tasks(current_time=510.0)
        self.assertEqual(len(trig_results), 1)
        self.assertTrue(trig_results[0].success)


if __name__ == "__main__":
    unittest.main()
