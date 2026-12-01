"""
TaskPlanner Module for Part 15 — JARVIS Task Planner.
Translates structured AssistantRequest objects into deterministic, ordered TaskPlans without executing OS calls.
PURE PLANNING ENGINE ONLY — NO PYAUTOGUI, SUBPROCESS, OR OS EXECUTIONS.
"""

import time
from typing import Any, Callable, Dict, List, Optional, Tuple
from assistant.assistant_intent import AssistantIntent, RiskLevel
from assistant.assistant_request import AssistantRequest
from planner.planning_result import PlanningResult
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from utils.logger import logger


class TaskPlanner:
    """
    Deterministic Task Planner for JARVIS Assistant.
    Converts AssistantRequest models into structured, multi-step or single-step TaskPlans.
    """

    RISK_PRIORITY: Dict[str, int] = {
        "SAFE": 1,
        "LOW_RISK": 2,
        "CONFIRMATION_REQUIRED": 3,
        "HIGH_RISK": 4,
    }

    def __init__(self, plan_id_factory: Optional[Callable[[], str]] = None) -> None:
        """
        Initialize TaskPlanner.

        Args:
            plan_id_factory (Optional[Callable[[], str]]): Custom factory for deterministic plan IDs in tests.
        """
        self.plan_id_factory = plan_id_factory
        self._plan_counter = 0
        logger.info("TaskPlanner engine initialized.")

    def _generate_plan_id(self) -> str:
        """
        Generates a deterministic plan ID.
        """
        if self.plan_id_factory:
            return self.plan_id_factory()
        self._plan_counter += 1
        return f"plan_{self._plan_counter}"

    @classmethod
    def _validate_step_parameters(cls, intent_str: str, target: Optional[str], parameters: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validates required parameters for a step intent.
        Returns (is_valid, missing_reason).
        """
        if intent_str == "OPEN_APPLICATION":
            if not parameters.get("application") and not target:
                return False, "Application name is required to open an application."
        elif intent_str == "SEARCH":
            if not parameters.get("query"):
                return False, "Search query is required to perform a search."
        elif intent_str == "CREATE_FOLDER":
            if not parameters.get("folder_name") and not parameters.get("name") and not target:
                return False, "Folder name is required to create a folder."
        elif intent_str == "CREATE_FILE":
            if not parameters.get("file_name") and not parameters.get("name") and not target:
                return False, "File name is required to create a file."
        elif intent_str == "RENAME_FILE":
            if not target:
                return False, "Which file should I rename?"
            if not parameters.get("new_name"):
                return False, "New file name is required to rename a file."
        elif intent_str == "MOVE_FILE":
            if not target:
                return False, "Which file should I move?"
            if not parameters.get("destination"):
                return False, "Destination folder is required to move a file."
        elif intent_str == "OPEN_FILE":
            if not target and not parameters.get("file_name"):
                return False, "Which file should I open?"

        return True, ""

    def create_plan(
        self, request: AssistantRequest, plan_id: Optional[str] = None, timestamp: Optional[float] = None
    ) -> PlanningResult:
        """
        Creates a structured TaskPlan from an AssistantRequest.

        Args:
            request (AssistantRequest): Enriched AssistantRequest model.
            plan_id (Optional[str]): Explicit plan ID override for testing.
            timestamp (Optional[float]): Custom creation timestamp.

        Returns:
            PlanningResult: Structured planning result with created TaskPlan or error feedback.
        """
        if not request or request.intent == AssistantIntent.NONE or not request.original_text.strip():
            return PlanningResult(
                success=False,
                plan=None,
                message="I didn't receive a task to plan.",
                requires_clarification=False,
                error="EMPTY_REQUEST",
            )

        # Handle Unknown commands safely
        if request.intent == AssistantIntent.UNKNOWN or request.confidence < 0.70:
            return PlanningResult(
                success=False,
                plan=None,
                message="Could not determine the requested computer action.",
                requires_clarification=True,
                error="UNKNOWN_INTENT",
            )

        # Handle context clarification requirements from Part 13/14
        if request.requires_clarification:
            return PlanningResult(
                success=False,
                plan=None,
                message="I need more information to understand that command.",
                requires_clarification=True,
                error="CLARIFICATION_REQUIRED",
            )

        actual_plan_id = plan_id if plan_id else self._generate_plan_id()
        creation_time = timestamp if timestamp is not None else (request.timestamp or time.time())

        plan = TaskPlan(
            plan_id=actual_plan_id,
            original_request=request.original_text,
            created_at=creation_time,
            steps=[],
            overall_risk_level="SAFE",
            requires_confirmation=False,
            status="DRAFT",
            explanation="",
        )

        # 1. Multi-Step Request Planning
        if request.is_multi_step and request.steps_preview:
            highest_risk_val = 1
            highest_risk_str = "SAFE"
            any_confirmation = False

            for idx, s_info in enumerate(request.steps_preview, start=1):
                step_id = f"step_{idx}"
                intent_str = s_info.get("intent", "UNKNOWN")
                s_target = s_info.get("target")
                if not s_target and intent_str not in ("SEARCH", "TAKE_SCREENSHOT"):
                    s_target = request.target
                if intent_str == "MOVE_FILE" and s_target in ("PREVIOUS_RESULT", None):
                    s_target = "CURRENT_ITEM"
                s_params = s_info.get("parameters", {})
                clause_text = s_info.get("clause_text", "")
                s_risk_str = s_info.get("risk_level", "LOW_RISK")

                # Validation check
                is_valid, msg = self._validate_step_parameters(intent_str, s_target, s_params)
                if not is_valid:
                    plan.status = "BLOCKED"
                    plan.blocked_reason = msg
                    return PlanningResult(
                        success=False,
                        plan=plan,
                        message=msg,
                        requires_clarification=True,
                        error="MISSING_PARAMETER",
                    )

                # Dependencies
                deps = [f"step_{idx-1}"] if idx > 1 else []

                # Risk & confirmation calculation
                step_risk_val = self.RISK_PRIORITY.get(s_risk_str, 2)
                if step_risk_val > highest_risk_val:
                    highest_risk_val = step_risk_val
                    highest_risk_str = s_risk_str

                s_requires_conf = s_risk_str in ("CONFIRMATION_REQUIRED", "HIGH_RISK")
                if s_requires_conf:
                    any_confirmation = True

                s_status = "CONFIRMATION_REQUIRED" if s_requires_conf else "READY"
                s_explanation = f"Step {idx}: Perform {intent_str.lower().replace('_', ' ')} action."

                task_step = TaskStep(
                    step_id=step_id,
                    order=idx,
                    intent=intent_str,
                    target=s_target,
                    parameters=s_params,
                    dependencies=deps,
                    risk_level=s_risk_str,
                    requires_confirmation=s_requires_conf,
                    status=s_status,
                    explanation=s_explanation,
                )
                plan.add_step(task_step)

            plan.overall_risk_level = highest_risk_str
            plan.requires_confirmation = any_confirmation
            plan.status = "CONFIRMATION_REQUIRED" if any_confirmation else "READY"
            plan.explanation = f"Plan contains {plan.step_count()} steps: {request.original_text}."

            return PlanningResult(
                success=True,
                plan=plan,
                message=f"Created multi-step plan with {plan.step_count()} steps.",
                requires_clarification=False,
                requires_confirmation=plan.requires_confirmation,
            )

        # 2. Single-Step Request Planning
        intent_str = str(request.intent)
        risk_str = str(request.risk_level)

        # Validation check
        is_valid, msg = self._validate_step_parameters(intent_str, request.target, request.parameters)
        if not is_valid:
            plan.status = "BLOCKED"
            plan.blocked_reason = msg
            return PlanningResult(
                success=False,
                plan=plan,
                message=msg,
                requires_clarification=True,
                error="MISSING_PARAMETER",
            )

        requires_conf = request.requires_confirmation or risk_str in ("CONFIRMATION_REQUIRED", "HIGH_RISK")
        step_status = "CONFIRMATION_REQUIRED" if requires_conf else "READY"

        explanation_str = f"Execute requested action: {intent_str.lower().replace('_', ' ')}."
        if request.target:
            explanation_str += f" for target '{request.target}'."

        single_step = TaskStep(
            step_id="step_1",
            order=1,
            intent=intent_str,
            target=request.target,
            parameters=request.parameters,
            dependencies=[],
            risk_level=risk_str,
            requires_confirmation=requires_conf,
            status=step_status,
            explanation=explanation_str,
        )
        plan.add_step(single_step)
        plan.overall_risk_level = risk_str
        plan.requires_confirmation = requires_conf
        plan.status = "CONFIRMATION_REQUIRED" if requires_conf else "READY"
        plan.explanation = f"Plan contains 1 step: {request.original_text}."

        return PlanningResult(
            success=True,
            plan=plan,
            message=f"Created plan with 1 step.",
            requires_clarification=False,
            requires_confirmation=plan.requires_confirmation,
        )
