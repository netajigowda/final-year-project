"""
ExecutionState Enum for Part 19 — JARVIS Task Execution Engine.
Defines lifecycle execution states for TaskPlans.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum


class ExecutionState(Enum):
    """
    TaskPlan execution lifecycle state enum.
    """
    IDLE = "IDLE"
    VALIDATING = "VALIDATING"
    WAITING_CONFIRMATION = "WAITING_CONFIRMATION"
    READY = "READY"
    RUNNING = "RUNNING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    PARTIALLY_COMPLETED = "PARTIALLY_COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    BLOCKED = "BLOCKED"
    EMERGENCY_STOPPED = "EMERGENCY_STOPPED"

    def __str__(self) -> str:
        return self.value
