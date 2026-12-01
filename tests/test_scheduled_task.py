"""
Unit Tests for ScheduledTask in Part 28 — Proactive Task Scheduling & Background Automation Engine.
"""

import unittest
from automation.scheduled_task import ScheduledTask


class TestScheduledTask(unittest.TestCase):
    """
    Test suite for ScheduledTask data model and post-init validations.
    """

    def test_01_valid_task_creation(self):
        task = ScheduledTask(
            task_id="sched_1",
            name="Daily News Search",
            target_request="Search for tech news",
            owner_user_id="user_owner",
            trigger_type="ONE_SHOT",
            delay_seconds=30.0,
        )
        self.assertEqual(task.task_id, "sched_1")
        self.assertEqual(task.trigger_type, "ONE_SHOT")
        self.assertTrue(task.requires_attended_identity)
        self.assertTrue(task.enabled)

    def test_02_invalid_task_id_raises_value_error(self):
        with self.assertRaises(ValueError):
            ScheduledTask(
                task_id="",
                name="Valid Name",
                target_request="Valid Request",
                owner_user_id="user_1",
            )

    def test_03_invalid_trigger_type_raises_value_error(self):
        with self.assertRaises(ValueError):
            ScheduledTask(
                task_id="t1",
                name="Valid Name",
                target_request="Valid Request",
                owner_user_id="user_1",
                trigger_type="INVALID_TYPE",
            )

    def test_04_to_dict_and_from_dict(self):
        task1 = ScheduledTask(
            task_id="sched_2",
            name="Backup Check",
            target_request="Check system backup status",
            owner_user_id="user_owner",
            trigger_type="INTERVAL",
            delay_seconds=600.0,
        )
        d = task1.to_dict()
        self.assertEqual(d["task_id"], "sched_2")
        self.assertEqual(d["trigger_type"], "INTERVAL")

        task2 = ScheduledTask.from_dict(d)
        self.assertEqual(task2.task_id, task1.task_id)
        self.assertEqual(task2.delay_seconds, 600.0)


if __name__ == "__main__":
    unittest.main()
