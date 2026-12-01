"""
ScheduleSerializer Implementation for Part 28 — Proactive Task Scheduling & Background Automation Engine.
Provides schema validation and safe JSON serialization/deserialization for ScheduledTask definitions.
PURE DATA SERIALIZER ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import json
import logging
from typing import Any, Dict, Optional, Tuple
from automation.scheduled_task import ScheduledTask

logger = logging.getLogger("MultimodalControl")

REQUIRED_SCHEDULED_TASK_FIELDS = {
    "task_id",
    "name",
    "target_request",
    "owner_user_id",
    "trigger_type",
}


class ScheduleSerializer:
    """
    Handles schema validation and JSON serialization/deserialization for ScheduledTask objects.
    """

    @staticmethod
    def validate_schema(data: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validates dictionary against required ScheduledTask schema fields.
        """
        if not isinstance(data, dict):
            return False, "SCHEMA_VALIDATION_FAILED: Input data must be a dictionary."

        missing = REQUIRED_SCHEDULED_TASK_FIELDS - set(data.keys())
        if missing:
            return False, f"SCHEMA_VALIDATION_FAILED: Missing required fields: {missing}"

        if not data.get("task_id") or not isinstance(data["task_id"], str):
            return False, "SCHEMA_VALIDATION_FAILED: 'task_id' must be a non-empty string."

        if not data.get("owner_user_id") or not isinstance(data["owner_user_id"], str):
            return False, "SCHEMA_VALIDATION_FAILED: 'owner_user_id' must be a non-empty string."

        return True, "Schema validation passed."

    @classmethod
    def serialize(cls, task: ScheduledTask) -> str:
        """
        Serializes a ScheduledTask object into a formatted JSON string.
        """
        if not isinstance(task, ScheduledTask):
            raise TypeError("Object to serialize must be an instance of ScheduledTask.")
        return json.dumps(task.to_dict(), indent=2)

    @classmethod
    def deserialize(cls, json_str: str) -> Tuple[Optional[ScheduledTask], Optional[str]]:
        """
        Deserializes a JSON string into a ScheduledTask object with schema validation.
        Returns: (ScheduledTask, error_message)
        """
        if not json_str or not isinstance(json_str, str):
            return None, "DESERIALIZATION_FAILED: Input string is empty or invalid."

        try:
            data = json.loads(json_str)
        except Exception as e:
            logger.warning(f"ScheduleSerializer JSONDecodeError: {e}")
            return None, f"DESERIALIZATION_FAILED: Invalid JSON string: {e}"

        valid, msg = cls.validate_schema(data)
        if not valid:
            return None, msg

        try:
            task = ScheduledTask.from_dict(data)
            return task, None
        except Exception as e:
            return None, f"DESERIALIZATION_FAILED: Failed to reconstruct ScheduledTask: {e}"
