"""
Unit Tests for ScheduleSerializer in Part 28 — Proactive Task Scheduling & Background Automation Engine.
"""

import unittest
from automation.scheduled_task import ScheduledTask
from automation.schedule_serializer import ScheduleSerializer


class TestScheduleSerializer(unittest.TestCase):
    """
    Test suite for ScheduleSerializer JSON serialization and schema validation.
    """

    def setUp(self):
        self.task = ScheduledTask(
            task_id="t_ser_1",
            name="Serialize Test Task",
            target_request="Open google website",
            owner_user_id="owner_1",
            delay_seconds=60.0,
        )

    def test_01_serialize_and_deserialize_valid(self):
        json_str = ScheduleSerializer.serialize(self.task)
        self.assertIn("t_ser_1", json_str)

        deserialized_task, err = ScheduleSerializer.deserialize(json_str)
        self.assertIsNone(err)
        self.assertIsNotNone(deserialized_task)
        self.assertEqual(deserialized_task.task_id, "t_ser_1")
        self.assertEqual(deserialized_task.name, "Serialize Test Task")

    def test_02_deserialize_invalid_json_returns_error(self):
        task, err = ScheduleSerializer.deserialize("INVALID_JSON_STRING{")
        self.assertIsNone(task)
        self.assertIn("DESERIALIZATION_FAILED", err)

    def test_03_deserialize_missing_fields_returns_error(self):
        incomplete_json = '{"task_id": "t_inc", "name": "Incomplete"}'
        task, err = ScheduleSerializer.deserialize(incomplete_json)
        self.assertIsNone(task)
        self.assertIn("SCHEMA_VALIDATION_FAILED", err)


if __name__ == "__main__":
    unittest.main()
