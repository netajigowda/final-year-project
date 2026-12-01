"""
StepExecutionResult Model for Part 19 — JARVIS Task Execution Engine.
Encapsulates step-level execution status, ActionExecutor output, and verification state.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from execution.execution_state import ExecutionState


@dataclass
class StepExecutionResult:
    """
    Structured execution result model for an individual TaskStep.

    Attributes:
        step_id (str): Unique step identifier.
        order (int): Execution order sequence.
        intent (str): Intent string name.
        success (bool): True if step executed and verified successfully.
        executed (bool): True if ActionExecutor actually performed the action.
        verified (bool): True if step verification passed.
        state (str): ExecutionState string.
        message (str): Informational summary message.
        error (Optional[str]): Error description if step failed.
        started_at (Optional[float]): Timestamp step execution started.
        completed_at (Optional[float]): Timestamp step execution completed.
        action_result (Optional[Dict[str, Any]]): Serialized ActionResult dictionary.
        verification_message (str): Verification details message.
        metadata (Dict[str, Any]): Contextual metadata.
    """
    step_id: str
    order: int
    intent: str
    success: bool = False
    executed: bool = False
    verified: bool = False
    state: str = ExecutionState.IDLE.value
    message: str = ""
    error: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    action_result: Optional[Dict[str, Any]] = None
    verification_message: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts StepExecutionResult to a JSON-serializable dictionary.
        """
        return {
            "step_id": self.step_id,
            "order": self.order,
            "intent": self.intent,
            "success": self.success,
            "executed": self.executed,
            "verified": self.verified,
            "state": str(self.state),
            "message": self.message,
            "error": self.error,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "action_result": dict(self.action_result) if self.action_result else None,
            "verification_message": self.verification_message,
            "metadata": dict(self.metadata),
        }
