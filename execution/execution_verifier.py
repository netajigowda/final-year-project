"""
ExecutionVerifier Implementation for Part 19 — JARVIS Task Execution Engine.
Deterministically verifies action execution outcomes from ActionResult data.
PURE VERIFICATION MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from action.action_result import ActionResult
from planner.task_step import TaskStep


@dataclass
class VerificationResult:
    """
    Structured verification decision returned by ExecutionVerifier.

    Attributes:
        verified (bool): True if action verification passed.
        status (str): Verification status ('VERIFIED', 'EXECUTION_CONFIRMED', 'NOT_VERIFIABLE', 'FAILED').
        message (str): Human-readable verification explanation.
        details (Dict[str, Any]): Contextual verification metadata.
    """
    verified: bool = False
    status: str = "FAILED"
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts VerificationResult to a JSON-serializable dictionary.
        """
        return {
            "verified": self.verified,
            "status": str(self.status),
            "message": self.message,
            "details": dict(self.details),
        }


class ExecutionVerifier:
    """
    Deterministic verifier checking whether executed actions reported success.
    Extensible for future application, browser, file, and system state verifications.
    """

    def verify(self, step: TaskStep, action_result: Optional[ActionResult]) -> VerificationResult:
        """
        Evaluates step verification status safely from step intent and ActionResult output.
        """
        if step is None:
            return VerificationResult(
                verified=False,
                status="FAILED",
                message="Step is None; verification failed."
            )

        if action_result is None:
            return VerificationResult(
                verified=False,
                status="FAILED",
                message="ActionResult is None; action was not executed."
            )

        is_executed = action_result.executed or bool(getattr(action_result, "metadata", {}).get("dry_run"))
        if not is_executed or not action_result.success:
            return VerificationResult(
                verified=False,
                status="FAILED",
                message=f"Action execution reported failure or was blocked: {action_result.message}"
            )

        action_name = getattr(action_result, "action", str(step.intent))

        return VerificationResult(
            verified=True,
            status="EXECUTION_CONFIRMED",
            message=f"Execution reported success for action '{action_name}'. Deep verification is not implemented for this action.",
            details={
                "step_id": step.step_id,
                "action": action_name,
                "executed": action_result.executed,
                "success": action_result.success,
            }
        )
