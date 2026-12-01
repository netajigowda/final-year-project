"""
ExecutionResult Model for Part 19 — JARVIS Task Execution Engine.
Encapsulates complete TaskPlan execution report and lifecycle metadata.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from execution.execution_state import ExecutionState
from execution.step_execution_result import StepExecutionResult


@dataclass
class ExecutionResult:
    """
    Structured overall plan execution result.

    Attributes:
        success (bool): True if all steps executed and verified successfully.
        state (str): Final plan ExecutionState string.
        plan_id (str): TaskPlan ID.
        original_request (str): Original user request.
        total_steps (int): Total steps in plan.
        completed_steps (int): Number of successfully executed steps.
        failed_step_id (Optional[str]): Step ID of first failed step if any.
        step_results (List[StepExecutionResult]): Results for each step evaluated.
        message (str): Informational plan execution summary.
        error (Optional[str]): Error description if plan failed or blocked.
        started_at (Optional[float]): Timestamp execution started.
        completed_at (Optional[float]): Timestamp execution completed.
        metadata (Dict[str, Any]): Additional execution metadata.
    """
    success: bool = False
    state: str = ExecutionState.IDLE.value
    plan_id: str = ""
    original_request: str = ""
    total_steps: int = 0
    completed_steps: int = 0
    failed_step_id: Optional[str] = None
    step_results: List[StepExecutionResult] = field(default_factory=list)
    message: str = ""
    error: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_complete(self) -> bool:
        """
        Returns True ONLY if execution state is COMPLETED and success is True.
        """
        return self.state == ExecutionState.COMPLETED.value and self.success

    def has_failure(self) -> bool:
        """
        Returns True if any executed step failed or plan state is FAILED / PARTIALLY_COMPLETED / BLOCKED.
        """
        return not self.success or any(not s.success for s in self.step_results)

    def get_failed_step(self) -> Optional[StepExecutionResult]:
        """
        Returns the first StepExecutionResult that failed, or None.
        """
        for step_res in self.step_results:
            if not step_res.success:
                return step_res
        return None

    def get_completed_steps(self) -> List[StepExecutionResult]:
        """
        Returns list of successfully completed StepExecutionResults.
        """
        return [step_res for step_res in self.step_results if step_res.success]

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts ExecutionResult to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "state": str(self.state),
            "plan_id": self.plan_id,
            "original_request": self.original_request,
            "total_steps": self.total_steps,
            "completed_steps": self.completed_steps,
            "failed_step_id": self.failed_step_id,
            "step_results": [s.to_dict() for s in self.step_results],
            "message": self.message,
            "error": self.error,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "metadata": dict(self.metadata),
        }
