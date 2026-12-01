"""
PlanningResult Data Model for Part 15 — JARVIS Task Planner.
Encapsulates planning outcomes, created TaskPlans, feedback messages, and clarification requirements.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from planner.task_plan import TaskPlan


@dataclass
class PlanningResult:
    """
    Data model representing the outcome of a TaskPlanner planning request.

    Attributes:
        success (bool): True if planning produced a valid, executable or confirmation-ready plan.
        plan (Optional[TaskPlan]): The created TaskPlan object, if any.
        message (str): Human-readable feedback explaining planning outcome.
        requires_clarification (bool): True if request is ambiguous or missing required parameters.
        requires_confirmation (bool): True if plan contains steps requiring user confirmation.
        error (Optional[str]): Error code or status string if planning failed.
        metadata (Dict[str, Any]): Additional planning metadata.
    """

    success: bool
    plan: Optional[TaskPlan] = None
    message: str = ""
    requires_clarification: bool = False
    requires_confirmation: bool = False
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts PlanningResult to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "plan": self.plan.to_dict() if self.plan else None,
            "message": self.message,
            "requires_clarification": self.requires_clarification,
            "requires_confirmation": self.requires_confirmation,
            "error": self.error,
            "metadata": self.metadata,
        }
