"""
Unit Tests for ScheduleStore in Part 28 — Proactive Task Scheduling & Background Automation Engine.
"""

import os
import tempfile
import unittest
from automation.scheduled_task import ScheduledTask
from automation.schedule_store import ScheduleStore


class TestScheduleStore(unittest.TestCase):
    """
    Test suite for ScheduleStore persistent storage engine.
    """

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.storage_file = os.path.join(self.temp_dir, "test_scheduled_tasks.json")
        self.store = ScheduleStore(storage_file=self.storage_file)
        self.task1 = ScheduledTask(
            task_id="t_store_1",
            name="Task 1",
            target_request="Search for java tutorials",
            owner_user_id="user_owner_1",
            delay_seconds=30.0,
            next_run_at=1000.0,
        )

    def tearDown(self):
        if os.path.exists(self.temp_dir):
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_01_save_and_get_task(self):
        saved, msg = self.store.save_task(self.task1)
        self.assertTrue(saved)

        retrieved = self.store.get_task("t_store_1", user_id="user_owner_1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Task 1")

    def test_02_user_isolation(self):
        self.store.save_task(self.task1)
        # Blocked access for user_owner_2
        retrieved = self.store.get_task("t_store_1", user_id="user_owner_2")
        self.assertIsNone(retrieved)

    def test_03_list_due_tasks(self):
        self.store.save_task(self.task1)
        due_tasks = self.store.list_due_tasks(current_time=1005.0)  # Next run was 1000.0
        self.assertEqual(len(due_tasks), 1)
        self.assertEqual(due_tasks[0].task_id, "t_store_1")

        not_due = self.store.list_due_tasks(current_time=990.0)
        self.assertEqual(len(not_due), 0)

    def test_04_disable_and_delete_task(self):
        self.store.save_task(self.task1)
        disabled, _ = self.store.disable_task("t_store_1", user_id="user_owner_1")
        self.assertTrue(disabled)

        retrieved = self.store.get_task("t_store_1", user_id="user_owner_1")
        self.assertFalse(retrieved.enabled)

        deleted, _ = self.store.delete_task("t_store_1", user_id="user_owner_1")
        self.assertTrue(deleted)
        self.assertIsNone(self.store.get_task("t_store_1"))


if __name__ == "__main__":
    unittest.main()
