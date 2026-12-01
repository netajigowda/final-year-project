"""
TaskStep Data Model for Part 15 — JARVIS Task Planner.
Represents an individual planned step in a multi-step or single-step task plan.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class TaskStep:
    """
    Data model representing a single step within a TaskPlan.

    Attributes:
        step_id (str): Unique step identifier within plan (e.g. 'step_1').
        order (int): 1-indexed execution order sequence.
        intent (str): String representation of step intent enum.
        target (Optional[str]): Symbolic target or resource name.
        parameters (Dict[str, Any]): Structured parameters required for step.
        dependencies (List[str]): List of step_ids that must complete before this step.
        risk_level (str): Safety risk classification for step.
        requires_confirmation (bool): True if step requires explicit user confirmation.
        status (str): Execution readiness status ('PENDING', 'READY', 'BLOCKED', 'CONFIRMATION_REQUIRED', 'COMPLETED', 'FAILED').
        explanation (str): Human-readable explanation of step purpose.
    """

    step_id: str
    order: int
    intent: str
    target: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    risk_level: str = "LOW_RISK"
    requires_confirmation: bool = False
    status: str = "READY"
    explanation: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts TaskStep to a JSON-serializable dictionary.
        """
        return {
            "step_id": self.step_id,
            "order": self.order,
            "intent": self.intent,
            "target": self.target,
            "parameters": self.parameters,
            "dependencies": list(self.dependencies),
            "risk_level": self.risk_level,
            "requires_confirmation": self.requires_confirmation,
            "status": self.status,
            "explanation": self.explanation,
        }
