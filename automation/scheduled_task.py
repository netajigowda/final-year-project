"""
ScheduledTask Data Model for Part 28 — Proactive Task Scheduling & Background Automation Engine.
Encapsulates a time-triggered or background automation task definition, execution state, and user binding.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ScheduledTask:
    """
    Represents a scheduled background automation task template and its runtime state.

    Attributes:
        task_id (str): Unique identifier for the scheduled task.
        name (str): Human-readable task name.
        target_request (str): Natural language request phrase or workflow prompt to execute.
        workflow_id (Optional[str]): Bound Part 27 workflow ID, if scheduling a stored macro.
        trigger_type (str): Trigger mode ('ONE_SHOT', 'RECURRING_CRON', 'INTERVAL').
        delay_seconds (Optional[float]): Delay or interval in seconds for timer triggers.
        cron_expression (Optional[str]): 5-field cron string for cron triggers.
        owner_user_id (str): User ID of the schedule owner.
        requires_attended_identity (bool): Whether an active biometric session is required.
        enabled (bool): Whether this task is active and eligible for execution.
        created_at (float): Timestamp of task creation.
        last_run_at (Optional[float]): Timestamp of last execution.
        next_run_at (Optional[float]): Timestamp of next scheduled run.
        execution_count (int): Total execution attempts.
        failed_count (int): Total failed execution attempts.
        last_status (str): Status of last run ('PENDING', 'SUCCESS', 'FAILED', 'DISABLED', 'BLOCKED').
        metadata (Dict[str, Any]): Additional operational metadata.
    """

    task_id: str
    name: str
    target_request: str
    owner_user_id: str
    workflow_id: Optional[str] = None
    trigger_type: str = "ONE_SHOT"
    delay_seconds: Optional[float] = None
    cron_expression: Optional[str] = None
    requires_attended_identity: bool = True
    enabled: bool = True
    created_at: float = field(default_factory=time.time)
    last_run_at: Optional[float] = None
    next_run_at: Optional[float] = None
    execution_count: int = 0
    failed_count: int = 0
    last_status: str = "PENDING"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.task_id or not isinstance(self.task_id, str):
            raise ValueError("ScheduledTask requires a non-empty string 'task_id'.")
        if not self.name or not isinstance(self.name, str):
            raise ValueError("ScheduledTask requires a non-empty string 'name'.")
        if not self.target_request or not isinstance(self.target_request, str):
            raise ValueError("ScheduledTask requires a non-empty string 'target_request'.")
        if not self.owner_user_id or not isinstance(self.owner_user_id, str):
            raise ValueError("ScheduledTask requires a non-empty string 'owner_user_id'.")

        self.trigger_type = str(self.trigger_type).upper()
        if self.trigger_type not in ("ONE_SHOT", "RECURRING_CRON", "INTERVAL"):
            raise ValueError(f"Invalid trigger_type '{self.trigger_type}'. Must be ONE_SHOT, RECURRING_CRON, or INTERVAL.")

    def to_dict(self) -> Dict[str, Any]:
        """Converts ScheduledTask instance to a dictionary."""
        return {
            "task_id": self.task_id,
            "name": self.name,
            "target_request": self.target_request,
            "workflow_id": self.workflow_id,
            "trigger_type": self.trigger_type,
            "delay_seconds": self.delay_seconds,
            "cron_expression": self.cron_expression,
            "owner_user_id": self.owner_user_id,
            "requires_attended_identity": self.requires_attended_identity,
            "enabled": self.enabled,
            "created_at": self.created_at,
            "last_run_at": self.last_run_at,
            "next_run_at": self.next_run_at,
            "execution_count": self.execution_count,
            "failed_count": self.failed_count,
            "last_status": self.last_status,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScheduledTask":
        """Creates ScheduledTask instance from a dictionary with validation."""
        if not isinstance(data, dict):
            raise TypeError("Data for ScheduledTask.from_dict must be a dictionary.")

        return cls(
            task_id=str(data.get("task_id", "")),
            name=str(data.get("name", "")),
            target_request=str(data.get("target_request", "")),
            owner_user_id=str(data.get("owner_user_id", "")),
            workflow_id=data.get("workflow_id"),
            trigger_type=str(data.get("trigger_type", "ONE_SHOT")),
            delay_seconds=data.get("delay_seconds"),
            cron_expression=data.get("cron_expression"),
            requires_attended_identity=bool(data.get("requires_attended_identity", True)),
            enabled=bool(data.get("enabled", True)),
            created_at=float(data.get("created_at", time.time())),
            last_run_at=data.get("last_run_at"),
            next_run_at=data.get("next_run_at"),
            execution_count=int(data.get("execution_count", 0)),
            failed_count=int(data.get("failed_count", 0)),
            last_status=str(data.get("last_status", "PENDING")),
            metadata=dict(data.get("metadata", {})),
        )
