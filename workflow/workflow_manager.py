"""
WorkflowManager Implementation for Part 27 — Intelligent Task Learning & Workflow Memory.
Coordinates workflow learning, sanitization, validation, matching, and safe replay plan generation.
ENFORCES SINGLE GATEWAY ARCHITECTURE — NO DIRECT OS CONTROL, SUBPROCESS, OR PYAUTOGUI IMPORTS.
"""

import uuid
import time
import logging
from typing import Any, Dict, List, Optional, Tuple

from audit.audit_event_type import AuditEventType
from audit.audit_severity import AuditSeverity
from authentication.user_role import UserRole
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_matcher import WorkflowMatcher
from workflow.workflow_memory import WorkflowMemory
from workflow.workflow_policy import WorkflowPolicy
from workflow.workflow_result import WorkflowResult
from workflow.workflow_step import WorkflowStep

logger = logging.getLogger("MultimodalControl")


class WorkflowManager:
    """
    High-level orchestration manager for intelligent workflow learning, memory, matching, and replay.
    """

    def __init__(
        self,
        memory: Optional[WorkflowMemory] = None,
        matcher: Optional[WorkflowMatcher] = None,
        policy: Optional[WorkflowPolicy] = None,
        audit_logger: Optional[Any] = None,
    ) -> None:
        self.policy: WorkflowPolicy = policy or WorkflowPolicy()
        self.matcher: WorkflowMatcher = matcher or WorkflowMatcher(policy=self.policy)
        self.memory: WorkflowMemory = memory or WorkflowMemory()
        self.audit_logger: Optional[Any] = audit_logger

    def _log_audit(
        self,
        event_type: AuditEventType,
        user_id: str,
        message: str,
        severity: AuditSeverity = AuditSeverity.INFO,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self.audit_logger:
            try:
                self.audit_logger.log_event(
                    event_type=event_type,
                    severity=severity,
                    user_id=user_id,
                    message=message,
                    metadata=metadata,
                )
            except Exception as e:
                logger.warning(f"WorkflowManager audit logging failed: {e}")

    def learn_workflow(
        self,
        request_text: str,
        task_plan: TaskPlan,
        execution_result: Any,
        user_id: str,
        user_role: UserRole,
        name: Optional[str] = None,
        validation_result: Optional[Any] = None,
        confirmation_result: Optional[Any] = None,
        emergency_stopped: bool = False,
    ) -> WorkflowResult:
        """
        Learns a new workflow strictly from a successfully completed execution path.
        Rejects learning if execution failed, cancelled, emergency stopped, or unallowed user role.
        """
        now = time.time()

        # 1. Identity & Role Enforcement
        role_allowed, role_msg = self.policy.is_role_allowed(user_role)
        if not role_allowed:
            self._log_audit(
                AuditEventType.WORKFLOW_REJECTED,
                user_id,
                f"Workflow learning rejected: {role_msg}",
                severity=AuditSeverity.WARNING,
            )
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason=role_msg,
                error="ROLE_RESTRICTION",
                timestamp=now,
            )

        # 2. Safety & Gate Checks
        if emergency_stopped:
            self._log_audit(AuditEventType.WORKFLOW_REJECTED, user_id, "Workflow learning blocked: Emergency stop occurred.", AuditSeverity.HIGH)
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason="EMERGENCY_STOP_BLOCKED: Cannot learn workflow during emergency stop.",
                error="EMERGENCY_STOP",
                timestamp=now,
            )

        if validation_result and not getattr(validation_result, "is_valid", True):
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason="SAFETY_VALIDATION_FAILED: Task plan failed safety validation.",
                error="SAFETY_VALIDATION_FAILED",
                timestamp=now,
            )

        if confirmation_result and getattr(confirmation_result, "status", "") in ("REJECTED", "EXPIRED", "INVALID"):
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason="CONFIRMATION_REJECTED: Task confirmation was rejected or invalid.",
                error="CONFIRMATION_REJECTED",
                timestamp=now,
            )

        # 3. Execution Outcome Enforcement
        exec_success = getattr(execution_result, "success", False) if execution_result else False
        plan_status = getattr(task_plan, "status", "") if task_plan else ""

        if not exec_success or plan_status == "CANCELLED":
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason="EXECUTION_FAILED: Workflows can only be learned from successfully executed tasks.",
                error="EXECUTION_FAILED",
                timestamp=now,
            )

        if not task_plan or not task_plan.steps:
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason="EMPTY_PLAN: Provided TaskPlan contains no steps to learn.",
                error="EMPTY_PLAN",
                timestamp=now,
            )

        # 4. Convert TaskSteps to WorkflowSteps & Sanitize Parameters
        wf_steps: List[WorkflowStep] = []
        was_any_sanitized = False

        for idx, t_step in enumerate(task_plan.steps, start=1):
            san_params, was_san = self.policy.sanitize_parameters(getattr(t_step, "parameters", {}))
            if was_san:
                was_any_sanitized = True

            wf_step = WorkflowStep(
                step_id=f"wf_step_{idx}",
                order=idx,
                intent=getattr(t_step, "intent", "UNKNOWN"),
                sanitized_parameters=san_params,
                dependency_information=list(getattr(t_step, "dependencies", [])),
                expected_action_type="ACTION",
            )
            wf_steps.append(wf_step)

        if was_any_sanitized:
            self._log_audit(
                AuditEventType.WORKFLOW_PARAMETER_SANITIZED,
                user_id,
                "Workflow parameters contained sensitive values that were redacted prior to learning.",
            )

        # 5. Step Validation & Step Limit Enforcement
        steps_ok, steps_msg = self.policy.validate_steps(wf_steps)
        if not steps_ok:
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason=steps_msg,
                error="INVALID_STEPS",
                timestamp=now,
            )

        # 6. Recursion & Duplicate Trigger Check
        norm_trigger = self.matcher.normalize_text(request_text)
        user_wfs = self.memory.list_workflows_for_user(user_id, include_disabled=True)
        rec_ok, rec_msg = self.policy.check_recursion(norm_trigger, user_wfs)
        if not rec_ok:
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason=rec_msg,
                error="CIRCULAR_WORKFLOW_BLOCKED",
                timestamp=now,
            )

        # 7. Create & Store WorkflowDefinition
        wf_id = f"wf_{uuid.uuid4().hex[:8]}"
        wf_name = name or (request_text[:40].strip() if request_text else "Learned Workflow")

        wf = WorkflowDefinition(
            workflow_id=wf_id,
            name=wf_name,
            description=request_text,
            normalized_trigger=norm_trigger,
            ordered_steps=wf_steps,
            owner_user_id=user_id,
            created_at=now,
            updated_at=now,
            successful_execution_count=1,
            failed_execution_count=0,
            last_execution_status="SUCCESS",
            enabled=True,
        )

        saved, save_msg = self.memory.save_workflow(wf)
        if not saved:
            return WorkflowResult(
                success=False,
                operation="LEARN",
                reason=save_msg,
                error="STORAGE_FAILED",
                timestamp=now,
            )

        self._log_audit(
            AuditEventType.WORKFLOW_CREATED,
            user_id,
            f"Successfully learned new workflow '{wf_name}' (id={wf_id}) from request '{request_text}'.",
        )

        return WorkflowResult(
            success=True,
            operation="LEARN",
            workflow_id=wf_id,
            matched_workflow=wf,
            reason=f"Successfully learned workflow '{wf_name}'.",
            timestamp=now,
        )

    def match_workflow(
        self,
        request_text: str,
        user_id: str,
        user_role: UserRole,
    ) -> WorkflowResult:
        """
        Finds a candidate workflow matching the request text for the authenticated user.
        """
        now = time.time()

        role_allowed, role_msg = self.policy.is_role_allowed(user_role)
        if not role_allowed:
            return WorkflowResult(
                success=False,
                operation="MATCH",
                reason=role_msg,
                error="ROLE_RESTRICTION",
                timestamp=now,
            )

        user_wfs = self.memory.list_workflows_for_user(user_id, include_disabled=False)
        matched_wf, confidence, reason = self.matcher.find_best_match(request_text, user_wfs)

        if matched_wf:
            self._log_audit(
                AuditEventType.WORKFLOW_MATCHED,
                user_id,
                f"Matched workflow '{matched_wf.name}' (confidence={confidence:.3f}) for request '{request_text}'.",
            )
            return WorkflowResult(
                success=True,
                operation="MATCH",
                workflow_id=matched_wf.workflow_id,
                matched_workflow=matched_wf,
                confidence=confidence,
                reason=reason,
                timestamp=now,
            )
        else:
            self._log_audit(
                AuditEventType.WORKFLOW_REJECTED,
                user_id,
                f"Workflow matching failed for request '{request_text}': {reason}",
            )
            return WorkflowResult(
                success=False,
                operation="MATCH",
                confidence=confidence,
                reason=reason,
                error="NO_MATCH",
                timestamp=now,
            )

    def prepare_replay_plan(
        self,
        workflow: WorkflowDefinition,
        user_id: str,
        user_role: UserRole,
    ) -> Tuple[Optional[TaskPlan], WorkflowResult]:
        """
        Constructs a native TaskPlan from a stored WorkflowDefinition for safe execution.
        Must re-enter existing PlanSafetyGate, AuthorizationManager, ConfirmationManager, and TaskExecutor.
        """
        now = time.time()

        access_ok, access_msg = self.policy.can_user_access_workflow(user_id, user_role, workflow)
        if not access_ok:
            return None, WorkflowResult(
                success=False,
                operation="REPLAY",
                workflow_id=workflow.workflow_id,
                reason=access_msg,
                error="ACCESS_DENIED",
                timestamp=now,
            )

        if not workflow.enabled:
            return None, WorkflowResult(
                success=False,
                operation="REPLAY",
                workflow_id=workflow.workflow_id,
                reason=f"WORKFLOW_DISABLED: Workflow '{workflow.workflow_id}' is disabled.",
                error="WORKFLOW_DISABLED",
                timestamp=now,
            )

        plan = TaskPlan(
            plan_id=f"plan_replay_{uuid.uuid4().hex[:8]}",
            original_request=workflow.description,
            created_at=now,
            status="READY",
            explanation=f"Replaying learned workflow '{workflow.name}' (id={workflow.workflow_id}).",
        )

        for step in workflow.ordered_steps:
            t_step = TaskStep(
                step_id=f"step_{step.order}",
                order=step.order,
                intent=step.intent,
                parameters=dict(step.sanitized_parameters),
                dependencies=list(step.dependency_information),
                status="READY",
                explanation=f"Step {step.order} ({step.intent}) replayed from workflow '{workflow.name}'.",
            )
            plan.add_step(t_step)

        self._log_audit(
            AuditEventType.WORKFLOW_REPLAY_STARTED,
            user_id,
            f"Replay started for workflow '{workflow.name}' (id={workflow.workflow_id}) with {len(plan.steps)} steps.",
        )

        return plan, WorkflowResult(
            success=True,
            operation="REPLAY",
            workflow_id=workflow.workflow_id,
            matched_workflow=workflow,
            task_plan=plan,
            reason=f"Replay plan reconstructed with {len(plan.steps)} steps.",
            timestamp=now,
        )

    def record_replay_result(
        self,
        workflow_id: str,
        success: bool,
        user_id: str,
    ) -> None:
        """
        Updates workflow execution statistics following a replay attempt.
        Disables workflow if consecutive failures exceed policy limit.
        """
        wf = self.memory.get_workflow(workflow_id, user_id=user_id)
        if not wf:
            return

        self.memory.update_execution_stats(workflow_id, success)

        if success:
            self._log_audit(
                AuditEventType.WORKFLOW_REPLAY_COMPLETED,
                user_id,
                f"Replay succeeded for workflow '{wf.name}' (id={workflow_id}).",
            )
        else:
            self._log_audit(
                AuditEventType.WORKFLOW_REPLAY_FAILED,
                user_id,
                f"Replay failed for workflow '{wf.name}' (id={workflow_id}).",
                severity=AuditSeverity.WARNING,
            )

            # Check if failure threshold reached
            if wf.failed_execution_count >= self.policy.max_consecutive_failures:
                self.memory.disable_workflow(workflow_id, user_id=user_id)
                self._log_audit(
                    AuditEventType.WORKFLOW_DISABLED,
                    user_id,
                    f"Workflow '{wf.name}' (id={workflow_id}) automatically disabled after {wf.failed_execution_count} failures.",
                    severity=AuditSeverity.HIGH,
                )

    def disable_workflow(self, workflow_id: str, user_id: str) -> Tuple[bool, str]:
        """
        Disables a workflow.
        """
        ok, msg = self.memory.disable_workflow(workflow_id, user_id=user_id)
        if ok:
            self._log_audit(AuditEventType.WORKFLOW_DISABLED, user_id, f"Manually disabled workflow '{workflow_id}'.")
        return ok, msg

    def delete_workflow(self, workflow_id: str, user_id: str) -> Tuple[bool, str]:
        """
        Deletes a workflow.
        """
        ok, msg = self.memory.delete_workflow(workflow_id, user_id=user_id)
        if ok:
            self._log_audit(AuditEventType.WORKFLOW_DELETED, user_id, f"Deleted workflow '{workflow_id}'.")
        return ok, msg

    def list_workflows(self, user_id: str, include_disabled: bool = False) -> List[WorkflowDefinition]:
        """
        Lists workflows owned by user.
        """
        return self.memory.list_workflows_for_user(user_id, include_disabled=include_disabled)
