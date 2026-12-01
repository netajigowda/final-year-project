"""
WorkflowStep Data Model for Part 27 — Intelligent Task Learning & Workflow Memory.
Represents a single structured step within a stored workflow definition.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class WorkflowStep:
    """
    Encapsulates a single step within a learned workflow sequence.

    Attributes:
        step_id (str): Unique step identifier.
        order (int): 1-indexed sequence order.
        intent (str): Canonical AssistantIntent string.
        sanitized_parameters (Dict[str, Any]): Parameters stripped of sensitive credentials.
        dependency_information (List[str]): List of step IDs this step depends on.
        expected_action_type (str): Operational classification (APPLICATION, BROWSER, FILE, SYSTEM, ACTION).
    """

    step_id: str
    order: int
    intent: str
    sanitized_parameters: Dict[str, Any] = field(default_factory=dict)
    dependency_information: List[str] = field(default_factory=list)
    expected_action_type: str = "ACTION"

    def __post_init__(self) -> None:
        if not self.step_id or not isinstance(self.step_id, str):
            raise ValueError("WorkflowStep requires a non-empty string 'step_id'.")
        if not isinstance(self.order, int) or self.order < 1:
            raise ValueError("WorkflowStep requires a positive integer 'order'.")
        if not self.intent or not isinstance(self.intent, str):
            raise ValueError("WorkflowStep requires a non-empty string 'intent'.")
        self.intent = self.intent.strip().upper()
        if not isinstance(self.sanitized_parameters, dict):
            self.sanitized_parameters = dict(self.sanitized_parameters or {})
        if not isinstance(self.dependency_information, list):
            self.dependency_information = list(self.dependency_information or [])
        if not self.expected_action_type or not isinstance(self.expected_action_type, str):
            self.expected_action_type = "ACTION"

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts WorkflowStep to a JSON-serializable dictionary.
        """
        return {
            "step_id": self.step_id,
            "order": self.order,
            "intent": self.intent,
            "sanitized_parameters": dict(self.sanitized_parameters),
            "dependency_information": list(self.dependency_information),
            "expected_action_type": self.expected_action_type,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowStep":
        """
        Creates WorkflowStep instance from dictionary with validation.
        """
        if not isinstance(data, dict):
            raise TypeError("Data for WorkflowStep.from_dict must be a dictionary.")

        return cls(
            step_id=str(data.get("step_id", "")),
            order=int(data.get("order", 1)),
            intent=str(data.get("intent", "")),
            sanitized_parameters=dict(data.get("sanitized_parameters", {})),
            dependency_information=list(data.get("dependency_information", [])),
            expected_action_type=str(data.get("expected_action_type", "ACTION")),
        )
