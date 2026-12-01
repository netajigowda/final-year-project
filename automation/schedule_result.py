"""
ScheduleResult Data Model for Part 28 — Proactive Task Scheduling & Background Automation Engine.
Standardized outcome data structure returned by Schedule operations.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from automation.scheduled_task import ScheduledTask


@dataclass
class ScheduleResult:
    """
    Encapsulates the result of a scheduled task operation.

    Attributes:
        success (bool): Whether the operation succeeded.
        operation (str): Operation type ('CREATE', 'CANCEL', 'TRIGGER', 'PAUSE', 'LIST').
        task_id (Optional[str]): Task ID associated with operation.
        task (Optional[ScheduledTask]): ScheduledTask instance if applicable.
        reason (str): Human-readable explanation or status message.
        error (Optional[str]): Error code if operation failed.
        timestamp (float): Timestamp of result creation.
        metadata (Dict[str, Any]): Additional operational metadata.
    """

    success: bool
    operation: str
    task_id: Optional[str] = None
    task: Optional[ScheduledTask] = None
    reason: str = ""
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Converts ScheduleResult to a dictionary."""
        return {
            "success": self.success,
            "operation": self.operation,
            "task_id": self.task_id,
            "task": self.task.to_dict() if self.task else None,
            "reason": self.reason,
            "error": self.error,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }
