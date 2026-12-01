"""
TaskScheduler Implementation for Part 28 — Proactive Task Scheduling & Background Automation Engine.
Coordinates scheduled task creation, cancellation, time evaluation, policy checks, identity integration, and execution dispatching.
ENFORCES SINGLE GATEWAY ARCHITECTURE — NO DIRECT OS CONTROL, SUBPROCESS, OR PYAUTOGUI IMPORTS.
"""

import uuid
import time
import logging
from typing import Any, Dict, List, Optional, Tuple

from audit.audit_event_type import AuditEventType
from audit.audit_severity import AuditSeverity
from authentication.user_role import UserRole
from automation.scheduled_task import ScheduledTask
from automation.schedule_policy import SchedulePolicy
from automation.schedule_result import ScheduleResult
from automation.schedule_store import ScheduleStore
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep

logger = logging.getLogger("MultimodalControl")


class TaskScheduler:
    """
    High-level background automation orchestrator for scheduling, trigger evaluation, and execution gating.
    """

    def __init__(
        self,
        store: Optional[ScheduleStore] = None,
        policy: Optional[SchedulePolicy] = None,
        workflow_manager: Optional[Any] = None,
        task_executor: Optional[Any] = None,
        safety_gate: Optional[Any] = None,
        confirmation_manager: Optional[Any] = None,
        identity_manager: Optional[Any] = None,
        audit_logger: Optional[Any] = None,
    ) -> None:
        self.policy: SchedulePolicy = policy or SchedulePolicy()
        self.store: ScheduleStore = store or ScheduleStore()
        self.workflow_manager: Optional[Any] = workflow_manager
        self.task_executor: Optional[Any] = task_executor
        self.safety_gate: Optional[Any] = safety_gate
        self.confirmation_manager: Optional[Any] = confirmation_manager
        self.identity_manager: Optional[Any] = identity_manager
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
                logger.warning(f"TaskScheduler audit logging failed: {e}")

    def schedule_task(
        self,
        target_request: str,
        owner_user_id: str,
        user_role: UserRole,
        name: Optional[str] = None,
        workflow_id: Optional[str] = None,
        trigger_type: str = "ONE_SHOT",
        delay_seconds: Optional[float] = None,
        cron_expression: Optional[str] = None,
        requires_attended_identity: bool = True,
    ) -> ScheduleResult:
        """
        Schedules a new background task or workflow for future execution.
        """
        now = time.time()

        # 1. Role Enforcement
        role_ok, role_msg = self.policy.is_role_allowed(user_role)
        if not role_ok:
            self._log_audit(
                AuditEventType.SECURITY_POLICY_VIOLATION,
                owner_user_id,
                f"Schedule creation rejected: {role_msg}",
                severity=AuditSeverity.WARNING,
            )
            return ScheduleResult(
                success=False,
                operation="CREATE",
                reason=role_msg,
                error="ROLE_RESTRICTION",
                timestamp=now,
            )

        # 2. Compute next run timestamp
        trigger_mode = str(trigger_type).upper()
        if trigger_mode not in ("ONE_SHOT", "RECURRING_CRON", "INTERVAL"):
            return ScheduleResult(
                success=False,
                operation="CREATE",
                reason=f"INVALID_TRIGGER_TYPE: Trigger mode '{trigger_type}' is unsupported.",
                error="INVALID_TRIGGER_TYPE",
                timestamp=now,
            )

        calc_delay = delay_seconds if delay_seconds is not None else 10.0
        next_run = now + calc_delay

        task_id = f"sched_{uuid.uuid4().hex[:8]}"
        task_name = name or f"Scheduled Task ({target_request[:30]})"

        task = ScheduledTask(
            task_id=task_id,
            name=task_name,
            target_request=target_request,
            owner_user_id=owner_user_id,
            workflow_id=workflow_id,
            trigger_type=trigger_mode,
            delay_seconds=calc_delay,
            cron_expression=cron_expression,
            requires_attended_identity=requires_attended_identity,
            enabled=True,
            created_at=now,
            next_run_at=next_run,
            last_status="PENDING",
        )

        # 3. Policy & Limit Validation
        user_tasks = self.store.list_tasks_for_user(owner_user_id, include_disabled=False)
        pol_ok, pol_msg = self.policy.validate_task_definition(task, len(user_tasks))
        if not pol_ok:
            return ScheduleResult(
                success=False,
                operation="CREATE",
                reason=pol_msg,
                error="POLICY_VIOLATION",
                timestamp=now,
            )

        # 4. Save to Store
        saved, save_msg = self.store.save_task(task)
        if not saved:
            return ScheduleResult(
                success=False,
                operation="CREATE",
                reason=save_msg,
                error="STORAGE_FAILED",
                timestamp=now,
            )

        self._log_audit(
            AuditEventType.SCHEDULED_TASK_CREATED,
            owner_user_id,
            f"Successfully scheduled task '{task_name}' (id={task_id}) for execution at {next_run:.1f}.",
        )

        return ScheduleResult(
            success=True,
            operation="CREATE",
            task_id=task_id,
            task=task,
            reason=f"Successfully scheduled task '{task_name}'.",
            timestamp=now,
        )

    def cancel_task(self, task_id: str, user_id: str, user_role: UserRole) -> ScheduleResult:
        """
        Cancels or disables an active scheduled task.
        """
        now = time.time()
        task = self.store.get_task(task_id)

        if not task:
            return ScheduleResult(
                success=False,
                operation="CANCEL",
                task_id=task_id,
                reason=f"TASK_NOT_FOUND: Scheduled task '{task_id}' does not exist.",
                error="TASK_NOT_FOUND",
                timestamp=now,
            )

        acc_ok, acc_msg = self.policy.can_user_access_task(user_id, user_role, task)
        if not acc_ok:
            return ScheduleResult(
                success=False,
                operation="CANCEL",
                task_id=task_id,
                reason=acc_msg,
                error="ACCESS_DENIED",
                timestamp=now,
            )

        ok, msg = self.store.disable_task(task_id, user_id=user_id)
        if ok:
            self._log_audit(
                AuditEventType.SCHEDULED_TASK_CANCELLED,
                user_id,
                f"Cancelled scheduled task '{task.name}' (id={task_id}).",
            )
            return ScheduleResult(
                success=True,
                operation="CANCEL",
                task_id=task_id,
                task=task,
                reason=f"Cancelled task '{task.name}'.",
                timestamp=now,
            )

        return ScheduleResult(
            success=False,
            operation="CANCEL",
            task_id=task_id,
            reason=msg,
            error="CANCEL_FAILED",
            timestamp=now,
        )

    def list_tasks(self, user_id: str, user_role: UserRole, include_disabled: bool = False) -> List[ScheduledTask]:
        """
        Lists tasks owned by user.
        """
        role_ok, _ = self.policy.is_role_allowed(user_role)
        if not role_ok:
            return []
        return self.store.list_tasks_for_user(user_id, include_disabled=include_disabled)

    def evaluate_and_trigger_due_tasks(self, current_time: Optional[float] = None) -> List[ScheduleResult]:
        """
        Evaluates background queue and executes tasks whose run time has been reached.
        """
        now = current_time or time.time()
        due_tasks = self.store.list_due_tasks(now)
        results = []

        for task in due_tasks:
            res = self._trigger_single_task(task, now)
            results.append(res)

        return results

    def _trigger_single_task(self, task: ScheduledTask, current_time: float) -> ScheduleResult:
        """
        Triggers execution for a single due task.
        """
        self._log_audit(
            AuditEventType.SCHEDULED_TASK_TRIGGERED,
            task.owner_user_id,
            f"Triggered scheduled task '{task.name}' (id={task.task_id}).",
        )

        # 1. Identity & Liveness Check for Attended Tasks
        if task.requires_attended_identity and self.identity_manager:
            try:
                verified = getattr(self.identity_manager, "is_session_active", lambda uid: True)(task.owner_user_id)
                if not verified:
                    self.store.update_execution_stats(task.task_id, success=False, last_run_at=current_time)
                    self._log_audit(
                        AuditEventType.UNATTENDED_EXECUTION_BLOCKED,
                        task.owner_user_id,
                        f"Blocked scheduled task '{task.name}' due to inactive user identity session.",
                        severity=AuditSeverity.WARNING,
                    )
                    return ScheduleResult(
                        success=False,
                        operation="TRIGGER",
                        task_id=task.task_id,
                        task=task,
                        reason="UNATTENDED_EXECUTION_BLOCKED: Identity session inactive.",
                        error="UNATTENDED_EXECUTION_BLOCKED",
                        timestamp=current_time,
                    )
            except Exception as e:
                logger.warning(f"Identity check failed during scheduled trigger: {e}")

        # 2. Generate or Replay TaskPlan
        plan: Optional[TaskPlan] = None

        if task.workflow_id and self.workflow_manager:
            wf = getattr(self.workflow_manager.memory, "get_workflow", lambda wid, uid: None)(task.workflow_id, task.owner_user_id)
            if wf:
                plan, replay_res = self.workflow_manager.prepare_replay_plan(wf, task.owner_user_id, UserRole.OWNER)
                if not replay_res.success:
                    self.store.update_execution_stats(task.task_id, success=False, last_run_at=current_time)
                    return ScheduleResult(
                        success=False,
                        operation="TRIGGER",
                        task_id=task.task_id,
                        task=task,
                        reason=f"WORKFLOW_REPLAY_FAILED: {replay_res.reason}",
                        error="WORKFLOW_REPLAY_FAILED",
                        timestamp=current_time,
                    )
        if not plan:
            plan = TaskPlan(
                plan_id=f"plan_sched_{uuid.uuid4().hex[:8]}",
                original_request=task.target_request,
                created_at=current_time,
                status="READY",
                explanation=f"Generated for scheduled task '{task.name}'.",
            )
            step = TaskStep(
                step_id="step_1",
                order=1,
                intent="SEARCH",
                parameters={"query": task.target_request},
                status="READY",
            )
            plan.add_step(step)

        # 3. Safety Gate Validation
        if self.safety_gate:
            try:
                val_fn = getattr(self.safety_gate, "validate", None) or getattr(self.safety_gate, "validate_plan", None)
                if val_fn:
                    val_res = val_fn(plan)
                    if not getattr(val_res, "is_valid", True) or not getattr(val_res, "is_safe", True):
                        self.store.update_execution_stats(task.task_id, success=False, last_run_at=current_time)
                        self._log_audit(
                            AuditEventType.SCHEDULED_TASK_FAILED,
                            task.owner_user_id,
                            f"Scheduled task '{task.name}' failed safety gate validation.",
                            severity=AuditSeverity.HIGH,
                        )
                        return ScheduleResult(
                            success=False,
                            operation="TRIGGER",
                            task_id=task.task_id,
                            task=task,
                            reason="SAFETY_GATE_REJECTED: Task plan failed safety validation.",
                            error="SAFETY_GATE_REJECTED",
                            timestamp=current_time,
                        )
            except Exception as e:
                logger.warning(f"Safety gate evaluation error: {e}")

        # 4. Confirmation Manager Integration for Sensitive Actions
        if self.confirmation_manager:
            for step in plan.steps:
                if getattr(step, "requires_confirmation", False):
                    conf_req = self.confirmation_manager.request_confirmation(
                        user_id=task.owner_user_id,
                        user_role=UserRole.OWNER,
                        action_description=f"Scheduled background step '{step.intent}'",
                        step_id=step.step_id,
                    )
                    if getattr(conf_req, "status", "") in ("REJECTED", "EXPIRED", "INVALID"):
                        self.store.update_execution_stats(task.task_id, success=False, last_run_at=current_time)
                        return ScheduleResult(
                            success=False,
                            operation="TRIGGER",
                            task_id=task.task_id,
                            task=task,
                            reason="CONFIRMATION_REJECTED: User rejected background action.",
                            error="CONFIRMATION_REJECTED",
                            timestamp=current_time,
                        )

        # 5. Task Executor Dispatch
        exec_success = True
        if self.task_executor:
            try:
                exec_res = self.task_executor.execute_plan(plan)
                exec_success = getattr(exec_res, "success", True)
            except Exception as e:
                logger.error(f"TaskExecutor execution error: {e}")
                exec_success = False

        # 6. Next Run Calculation for Recurring Tasks
        next_run = None
        if task.trigger_type == "INTERVAL" and task.delay_seconds:
            next_run = current_time + task.delay_seconds
        elif task.trigger_type == "RECURRING_CRON":
            next_run = current_time + (task.delay_seconds or 3600.0)

        self.store.update_execution_stats(
            task.task_id,
            success=exec_success,
            last_run_at=current_time,
            next_run_at=next_run,
        )

        # Auto-disable if consecutive failures threshold exceeded
        if not exec_success and task.failed_count >= self.policy.max_consecutive_failures:
            self.store.disable_task(task.task_id, user_id=task.owner_user_id)
            self._log_audit(
                AuditEventType.SCHEDULED_TASK_DISABLED,
                task.owner_user_id,
                f"Task '{task.name}' disabled after {task.failed_count} consecutive failures.",
                severity=AuditSeverity.HIGH,
            )

        if exec_success:
            self._log_audit(
                AuditEventType.SCHEDULED_TASK_COMPLETED,
                task.owner_user_id,
                f"Successfully completed scheduled task '{task.name}' (id={task.task_id}).",
            )
            return ScheduleResult(
                success=True,
                operation="TRIGGER",
                task_id=task.task_id,
                task=task,
                reason=f"Successfully executed task '{task.name}'.",
                timestamp=current_time,
            )
        else:
            self._log_audit(
                AuditEventType.SCHEDULED_TASK_FAILED,
                task.owner_user_id,
                f"Scheduled task '{task.name}' execution failed.",
                severity=AuditSeverity.WARNING,
            )
            return ScheduleResult(
                success=False,
                operation="TRIGGER",
                task_id=task.task_id,
                task=task,
                reason=f"Task execution failed for '{task.name}'.",
                error="EXECUTION_FAILED",
                timestamp=current_time,
            )
