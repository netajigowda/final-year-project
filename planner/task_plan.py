"""
TaskPlan Data Model for Part 15 — JARVIS Task Planner.
Encapsulates an ordered sequence of TaskSteps, aggregated risk, confirmation requirements, and plan lifecycle status.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
from planner.task_step import TaskStep


@dataclass
class TaskPlan:
    """
    Data model representing a structured TaskPlan produced by TaskPlanner.

    Attributes:
        plan_id (str): Unique plan identifier.
        original_request (str): Original user input string.
        created_at (float): Timestamp of plan creation.
        steps (List[TaskStep]): Ordered list of TaskStep objects.
        overall_risk_level (str): Highest risk level aggregated across all steps.
        requires_confirmation (bool): True if any step or plan requires user confirmation.
        status (str): Plan lifecycle status ('DRAFT', 'READY', 'CONFIRMATION_REQUIRED', 'BLOCKED', 'COMPLETED', 'CANCELLED').
        explanation (str): Human-readable overall explanation of plan.
        blocked_reason (Optional[str]): Explanation if plan status is BLOCKED.
    """

    plan_id: str
    original_request: str = ""
    created_at: float = field(default_factory=time.time)
    steps: List[TaskStep] = field(default_factory=list)
    overall_risk_level: str = "SAFE"
    requires_confirmation: bool = False
    status: str = "DRAFT"
    explanation: str = ""
    blocked_reason: Optional[str] = None

    def add_step(self, step: TaskStep) -> None:
        """
        Adds a TaskStep to the plan and updates ordering.
        """
        step.order = len(self.steps) + 1
        if not step.step_id:
            step.step_id = f"step_{step.order}"
        self.steps.append(step)

    def get_step(self, identifier: Union[str, int]) -> Optional[TaskStep]:
        """
        Retrieves a step by step_id (str) or order (1-indexed int).
        """
        if isinstance(identifier, int):
            for step in self.steps:
                if step.order == identifier:
                    return step
        elif isinstance(identifier, str):
            for step in self.steps:
                if step.step_id == identifier:
                    return step
        return None

    def step_count(self) -> int:
        """
        Returns number of steps in plan.
        """
        return len(self.steps)

    def is_ready(self) -> bool:
        """
        Returns True if plan status is READY or CONFIRMATION_REQUIRED and steps are present.
        """
        return self.status in ("READY", "CONFIRMATION_REQUIRED") and len(self.steps) > 0

    def cancel(self) -> None:
        """
        Cancels plan and sets status to CANCELLED.
        """
        self.status = "CANCELLED"
        for step in self.steps:
            step.status = "FAILED"

    def clear(self) -> None:
        """
        Clears all steps from plan.
        """
        self.steps.clear()
        self.status = "DRAFT"
        self.overall_risk_level = "SAFE"
        self.requires_confirmation = False
        self.blocked_reason = None

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts TaskPlan to a JSON-serializable dictionary.
        """
        return {
            "plan_id": self.plan_id,
            "original_request": self.original_request,
            "created_at": self.created_at,
            "steps": [step.to_dict() for step in self.steps],
            "overall_risk_level": self.overall_risk_level,
            "requires_confirmation": self.requires_confirmation,
            "status": self.status,
            "explanation": self.explanation,
            "blocked_reason": self.blocked_reason,
        }
