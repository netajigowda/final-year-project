"""
TaskExecutor Implementation for Part 19 — JARVIS Task Execution Engine.
Orchestrates step-by-step execution of approved TaskPlans exclusively through ActionExecutor.
PURE EXECUTION ORCHESTRATION ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import time
from typing import Any, Dict, List, Optional, Set, Tuple
from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from assistant.assistant_intent import AssistantIntent
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from confirmation.confirmation_manager import ConfirmationManager
from confirmation.confirmation_state import ConfirmationState
from execution.execution_result import ExecutionResult
from execution.execution_state import ExecutionState
from execution.execution_verifier import ExecutionVerifier, VerificationResult
from execution.step_execution_result import StepExecutionResult
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.plan_validation_result import PlanValidationResult
from safety.validation_result import ValidationResult

logger = logging.getLogger("MultimodalControl")


class TaskExecutor:
    """
    Deterministic task execution engine that validates pre-execution conditions
    and executes steps in dependency order strictly via ActionExecutor.
    """

    def __init__(
        self,
        action_executor: Optional[ActionExecutor] = None,
        plan_safety_gate: Optional[PlanSafetyGate] = None,
        authorization_manager: Optional[AuthorizationManager] = None,
        confirmation_manager: Optional[ConfirmationManager] = None,
        execution_verifier: Optional[ExecutionVerifier] = None,
        time_provider: Optional[Any] = None,
        audit_logger: Optional[Any] = None,
    ):
        self.action_executor: ActionExecutor = action_executor or ActionExecutor()
        self.plan_safety_gate: PlanSafetyGate = plan_safety_gate or PlanSafetyGate()
        self.authorization_manager: AuthorizationManager = authorization_manager or AuthorizationManager()
        self.confirmation_manager: ConfirmationManager = confirmation_manager or ConfirmationManager()
        self.execution_verifier: ExecutionVerifier = execution_verifier or ExecutionVerifier()
        self._time_provider = time_provider or time.time
        self.audit_logger = audit_logger

        self._cancelled: bool = False
        self._emergency_stopped: bool = False
        # plan_id -> status string
        self._active_sessions: Dict[str, str] = {}

    def _now(self) -> float:
        return float(self._time_provider())

    def cancel(self) -> None:
        """
        Signals cancellation for active plan execution.
        """
        self._cancelled = True
        logger.warning("TaskExecutor: Execution cancellation requested.")

    def is_cancelled(self) -> bool:
        return self._cancelled

    def reset_cancellation(self) -> None:
        self._cancelled = False

    def emergency_stop(self) -> Tuple[bool, str]:
        """
        Triggers immediate emergency stop of current task execution.
        Invokes safe STOP_CONTROL via ActionExecutor if possible.
        """
        self._emergency_stopped = True
        logger.warning("TaskExecutor: EMERGENCY STOP TRIGGERED.")


        stop_val = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="STOP_CONTROL")
        act_res = self.action_executor.execute(stop_val)


        return True, f"Emergency stop executed: {act_res.message}"

    def reset_execution_session(self, plan_id: Optional[str] = None) -> None:
        """
        Resets execution session state to allow re-running a plan.
        """
        self._cancelled = False
        self._emergency_stopped = False
        if plan_id:
            if plan_id in self._active_sessions:
                del self._active_sessions[plan_id]
        else:
            self._active_sessions.clear()

    def execute_plan(
        self,
        plan: Optional[TaskPlan],
        authenticated_user: Optional[User] = None,
        confirmation_id: Optional[str] = None,
    ) -> ExecutionResult:
        """
        Executes a TaskPlan step-by-step through ActionExecutor after validating all safety gates,
        user authorizations, and explicit confirmation approvals.
        """
        now_start = self._now()

        # PRE-EXECUTION CHECK 1: None or Empty Plan
        if plan is None or plan.step_count() == 0 or len(plan.steps) == 0:
            return ExecutionResult(
                success=False,
                state=ExecutionState.BLOCKED.value,
                plan_id=plan.plan_id if plan else "",
                original_request=plan.original_request if plan else "",
                message="Execution rejected: Plan is None or contains zero steps.",
                error="Plan is empty or None.",
                started_at=now_start,
                completed_at=now_start
            )

        # PRE-EXECUTION CHECK 2: Duplicate Execution Protection
        if plan.plan_id in self._active_sessions:
            sess_state = self._active_sessions[plan.plan_id]
            if sess_state in (ExecutionState.RUNNING.value, ExecutionState.COMPLETED.value):
                return ExecutionResult(
                    success=False,
                    state=ExecutionState.BLOCKED.value,
                    plan_id=plan.plan_id,
                    original_request=plan.original_request,
                    message=f"Duplicate execution blocked: Plan '{plan.plan_id}' is currently in state '{sess_state}'.",
                    error=f"Plan execution session active in state '{sess_state}'. Use reset_execution_session() to rerun.",
                    started_at=now_start,
                    completed_at=now_start
                )

        # PRE-EXECUTION CHECK 3: Safety Gate Validation
        val_res: PlanValidationResult = self.plan_safety_gate.validate(plan)
        if not val_res.is_valid or not val_res.is_safe:
            self._active_sessions[plan.plan_id] = ExecutionState.BLOCKED.value
            return ExecutionResult(
                success=False,
                state=ExecutionState.BLOCKED.value,
                plan_id=plan.plan_id,
                original_request=plan.original_request,
                total_steps=plan.step_count(),
                message=f"Execution blocked by Safety Gate ({val_res.status}): {val_res.message}",
                error=val_res.blocked_reason or val_res.message,
                started_at=now_start,
                completed_at=self._now()
            )

        # PRE-EXECUTION CHECK 4: User Authorization
        first_intent = plan.steps[0].intent if plan.steps else "NONE"
        is_authz, authz_msg = self.authorization_manager.is_authorized(authenticated_user, first_intent, plan)
        if not is_authz:
            self._active_sessions[plan.plan_id] = ExecutionState.BLOCKED.value
            return ExecutionResult(
                success=False,
                state=ExecutionState.BLOCKED.value,
                plan_id=plan.plan_id,
                original_request=plan.original_request,
                total_steps=plan.step_count(),
                message=f"Execution blocked by AuthorizationManager: {authz_msg}",
                error=authz_msg,
                started_at=now_start,
                completed_at=self._now()
            )

        # PRE-EXECUTION CHECK 5: Confirmation Manager Gating
        if val_res.requires_confirmation or plan.requires_confirmation:
            if not confirmation_id:
                # Query if active request is approved
                conf_req = self.confirmation_manager.get_confirmation(f"conf_{plan.plan_id}")
                if conf_req and conf_req.state == ConfirmationState.APPROVED.value:
                    confirmation_id = conf_req.confirmation_id

            if not confirmation_id:
                self._active_sessions[plan.plan_id] = ExecutionState.WAITING_CONFIRMATION.value
                return ExecutionResult(
                    success=False,
                    state=ExecutionState.WAITING_CONFIRMATION.value,
                    plan_id=plan.plan_id,
                    original_request=plan.original_request,
                    total_steps=plan.step_count(),
                    message="Execution paused: Plan requires explicit user confirmation.",
                    error="Confirmation required prior to execution.",
                    started_at=now_start,
                    completed_at=self._now()
                )

            conf_res = self.confirmation_manager.validate_confirmation(
                confirmation_id,
                authenticated_user.user_id if authenticated_user else "",
                plan
            )
            if not conf_res.success or conf_res.state != ConfirmationState.APPROVED.value:
                self._active_sessions[plan.plan_id] = ExecutionState.WAITING_CONFIRMATION.value
                return ExecutionResult(
                    success=False,
                    state=ExecutionState.WAITING_CONFIRMATION.value,
                    plan_id=plan.plan_id,
                    original_request=plan.original_request,
                    total_steps=plan.step_count(),
                    message=f"Execution paused: Confirmation is not approved ({conf_res.state}: {conf_res.reason}).",
                    error=conf_res.reason,
                    started_at=now_start,
                    completed_at=self._now()
                )

        # PRE-EXECUTION CHECKS PASSED -> BEGIN STEP EXECUTION LOOP
        self._active_sessions[plan.plan_id] = ExecutionState.RUNNING.value
        logger.info(f"TaskExecutor starting execution for plan '{plan.plan_id}' ('{plan.original_request}')")

        step_results: List[StepExecutionResult] = []
        completed_step_ids: Set[str] = set()
        failed_step_id: Optional[str] = None
        overall_state = ExecutionState.RUNNING.value

        # Sort steps by order sequence
        sorted_steps = sorted(plan.steps, key=lambda s: s.order)

        for step in sorted_steps:
            # Check Cancellation
            if self._cancelled:
                overall_state = ExecutionState.CANCELLED.value
                step_results.append(StepExecutionResult(
                    step_id=step.step_id,
                    order=step.order,
                    intent=str(step.intent),
                    success=False,
                    executed=False,
                    verified=False,
                    state=ExecutionState.CANCELLED.value,
                    message="Step skipped due to execution cancellation.",
                    error="Execution cancelled."
                ))
                break

            # Check Emergency Stop
            if self._emergency_stopped:
                overall_state = ExecutionState.EMERGENCY_STOPPED.value
                step_results.append(StepExecutionResult(
                    step_id=step.step_id,
                    order=step.order,
                    intent=str(step.intent),
                    success=False,
                    executed=False,
                    verified=False,
                    state=ExecutionState.EMERGENCY_STOPPED.value,
                    message="Step skipped due to emergency stop.",
                    error="Emergency stop active."
                ))
                break

            # Check Step Dependencies
            dep_failed = False
            for dep_id in step.dependencies:
                if dep_id not in completed_step_ids:
                    dep_failed = True
                    break

            if dep_failed:
                failed_step_id = step.step_id
                overall_state = ExecutionState.PARTIALLY_COMPLETED.value if len(completed_step_ids) > 0 else ExecutionState.FAILED.value
                step_results.append(StepExecutionResult(
                    step_id=step.step_id,
                    order=step.order,
                    intent=str(step.intent),
                    success=False,
                    executed=False,
                    verified=False,
                    state=ExecutionState.BLOCKED.value,
                    message=f"Step '{step.step_id}' blocked: dependency was not completed successfully.",
                    error="Step dependency failed."
                ))
                break  # Short-circuit execution loop!

            # EXECUTE STEP STRICTLY VIA ActionExecutor
            step_start = self._now()
            intent_val = step.intent.value if isinstance(step.intent, AssistantIntent) else str(step.intent)
            intent_str = str(intent_val).upper()

            logger.info(f"TaskExecutor executing step '{step.step_id}' (order {step.order}): {intent_str}")

            # Construct ValidationResult bridge for ActionExecutor
            step_val_result = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent=intent_str)
            setattr(step_val_result, "target", step.target)
            setattr(step_val_result, "parameters", step.parameters or {})
            act_res: ActionResult = self.action_executor.execute(
                step_val_result, parameters=step.parameters, target=step.target
            )


            # VERIFY STEP EXECUTION
            ver_res: VerificationResult = self.execution_verifier.verify(step, act_res)
            step_end = self._now()

            is_exec = act_res.executed or bool(getattr(act_res, "metadata", {}).get("dry_run"))
            step_success = is_exec and act_res.success and ver_res.verified
            step_state = ExecutionState.COMPLETED.value if step_success else ExecutionState.FAILED.value

            step_res = StepExecutionResult(
                step_id=step.step_id,
                order=step.order,
                intent=intent_str,
                success=step_success,
                executed=act_res.executed,
                verified=ver_res.verified,
                state=step_state,
                message=act_res.message,
                error=None if step_success else (act_res.message or "Step execution failed."),
                started_at=step_start,
                completed_at=step_end,
                action_result=act_res.to_dict(),
                verification_message=ver_res.message,
            )
            step_results.append(step_res)

            if not step_success:
                failed_step_id = step.step_id
                if len(completed_step_ids) > 0:
                    overall_state = ExecutionState.PARTIALLY_COMPLETED.value
                else:
                    overall_state = ExecutionState.FAILED.value

                logger.warning(f"TaskExecutor step '{step.step_id}' FAILED: {act_res.message}. Stopping plan execution.")
                break  # STOP IMMEDIATELY ON STEP FAILURE!

            completed_step_ids.add(step.step_id)

        # FINAL PLAN EXECUTION STATE ASSIGNMENT
        if len(completed_step_ids) == plan.step_count() and not self._cancelled and not self._emergency_stopped:
            overall_state = ExecutionState.COMPLETED.value

        now_completed = self._now()
        self._active_sessions[plan.plan_id] = overall_state

        is_success = (overall_state == ExecutionState.COMPLETED.value)
        summary_msg = f"Plan execution finished in state {overall_state}: {len(completed_step_ids)}/{plan.step_count()} steps completed."

        return ExecutionResult(
            success=is_success,
            state=overall_state,
            plan_id=plan.plan_id,
            original_request=plan.original_request,
            total_steps=plan.step_count(),
            completed_steps=len(completed_step_ids),
            failed_step_id=failed_step_id,
            step_results=step_results,
            message=summary_msg,
            error=None if is_success else f"Plan execution halted in state '{overall_state}'.",
            started_at=now_start,
            completed_at=now_completed,
        )
