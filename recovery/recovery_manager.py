"""
RecoveryManager Orchestrator for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Orchestrates task transactions, checkpoints, failure handling, retry policies, confirmation workflows,
and audit logging.
PURE MANAGEMENT MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from action.action_executor import ActionExecutor
from audit.audit_event_type import AuditEventType
from audit.audit_severity import AuditSeverity
from authentication.user import User
from confirmation.confirmation_manager import ConfirmationManager
from confirmation.confirmation_state import ConfirmationState
from execution.execution_result import ExecutionResult
from execution.execution_state import ExecutionState
from execution.step_execution_result import StepExecutionResult
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from recovery.action_reversibility import ActionReversibilityClassifier
from recovery.checkpoint import Checkpoint
from recovery.rollback_engine import RollbackEngine
from recovery.transaction import Transaction
from recovery.transaction_definition import ActionReversibility, RecoveryState, TransactionState

logger = logging.getLogger("MultimodalControl")


class RecoveryManager:
    """
    Central Orchestration Gateway for Task Recovery & Rollback in JARVIS Part 26.
    Connects TaskExecutor, RollbackEngine, ConfirmationManager, and AuditLogger.
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        action_executor: Optional[ActionExecutor] = None,
        confirmation_manager: Optional[ConfirmationManager] = None,
        audit_logger: Optional[Any] = None,
    ):
        self.config = config or {}
        rec_cfg = self.config.get("recovery", {})

        self.enabled: bool = bool(rec_cfg.get("enabled", True))
        self.rollback_enabled: bool = bool(rec_cfg.get("rollback_enabled", True))
        self.rollback_confirmation_required: bool = bool(rec_cfg.get("rollback_confirmation_required", True))
        self.max_retries: int = int(rec_cfg.get("max_retries", 1))
        self.checkpoint_enabled: bool = bool(rec_cfg.get("checkpoint_enabled", True))

        self.action_executor: ActionExecutor = action_executor or ActionExecutor()
        self.confirmation_manager: ConfirmationManager = confirmation_manager or ConfirmationManager()
        self.audit_logger: Optional[Any] = audit_logger

        self.classifier = ActionReversibilityClassifier()
        self.rollback_engine = RollbackEngine(action_executor=self.action_executor)

        # Active transaction registry: transaction_id -> Transaction
        self._transactions: Dict[str, Transaction] = {}

        logger.info(f"RecoveryManager initialized | enabled={self.enabled}, rollback={self.rollback_enabled}, max_retries={self.max_retries}.")

    def start_transaction(self, plan: TaskPlan, authenticated_user: Optional[User] = None) -> Transaction:
        """
        Initializes a new transaction for a multi-step task execution.
        """
        tx = Transaction(
            plan_id=plan.plan_id,
            user_id=authenticated_user.user_id if authenticated_user else None,
            user_role=str(authenticated_user.role) if authenticated_user else "UNKNOWN",
            started_at=time.time(),
            state=TransactionState.ACTIVE,
            recovery_state=RecoveryState.NOT_REQUIRED,
            max_retries=self.max_retries,
        )

        self._transactions[tx.transaction_id] = tx

        if self.audit_logger:
            self.audit_logger.log_event(
                event_type=AuditEventType.TASK_STARTED,
                severity=AuditSeverity.INFO,
                user_id=tx.user_id,
                user_role=tx.user_role,
                plan_id=plan.plan_id,
                message=f"Started transaction '{tx.transaction_id}' for plan '{plan.plan_id}'.",
            )

        logger.info(f"RecoveryManager started transaction '{tx.transaction_id}' for plan '{plan.plan_id}'.")
        return tx

    def record_checkpoint(
        self,
        transaction: Transaction,
        step: TaskStep,
        action_result_dict: Optional[Dict[str, Any]] = None,
    ) -> Checkpoint:
        """
        Records a completed step checkpoint in the active transaction history.
        """
        if not self.checkpoint_enabled:
            return None

        intent_str = str(step.intent)
        reversibility = self.classifier.classify_intent(intent_str)
        params = dict(step.parameters)

        inv_intent, inv_params, vdata = self.classifier.compute_inverse_action(
            intent_str=intent_str,
            step_params=params,
            action_result_meta=action_result_dict.get("metadata") if action_result_dict else None,
        )

        chk = Checkpoint(
            step_id=step.step_id,
            order=step.order,
            intent=intent_str,
            reversibility=reversibility,
            created_at=time.time(),
            inverse_intent=inv_intent,
            inverse_params=inv_params,
            verification_data=vdata,
        )

        transaction.add_checkpoint(chk)

        if self.audit_logger:
            self.audit_logger.log_event(
                event_type=AuditEventType.ACTION_EXECUTED,
                severity=AuditSeverity.INFO,
                user_id=transaction.user_id,
                user_role=transaction.user_role,
                plan_id=transaction.plan_id,
                action_name=intent_str,
                message=f"Created checkpoint '{chk.checkpoint_id}' for step '{step.step_id}' ({reversibility}).",
            )

        logger.info(f"Recorded Checkpoint '{chk.checkpoint_id}' for step '{step.step_id}' ({intent_str} -> {reversibility}).")
        return chk

    def handle_failure(
        self,
        transaction: Transaction,
        failed_step: TaskStep,
        step_exec_result: StepExecutionResult,
        plan: TaskPlan,
        authenticated_user: Optional[User] = None,
        task_executor: Optional[Any] = None,
        rollback_approved_override: Optional[bool] = None,
    ) -> Tuple[ExecutionResult, Transaction]:
        """
        Main recovery and rollback handler for task step failures.
        """
        transaction.failed_step_id = failed_step.step_id
        transaction.state = TransactionState.FAILED
        transaction.completed_at = time.time()

        user_id = authenticated_user.user_id if authenticated_user else None

        # Cross-User Security Check
        if transaction.user_id and user_id and transaction.user_id != user_id:
            logger.warning(f"Cross-user recovery BLOCKED: Transaction user '{transaction.user_id}' != Active user '{user_id}'.")
            transaction.recovery_state = RecoveryState.UNRECOVERABLE
            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.SECURITY_POLICY_VIOLATION,
                    severity=AuditSeverity.HIGH,
                    user_id=user_id,
                    user_role=str(authenticated_user.role) if authenticated_user else "UNKNOWN",
                    plan_id=plan.plan_id,
                    success=False,
                    message=f"Cross-user rollback blocked: TX user '{transaction.user_id}' mismatch.",
                )
            return self._build_execution_result(transaction, plan, ExecutionState.BLOCKED.value, "Cross-user recovery blocked by security policy."), transaction

        # Check for Retry Option (Transient Failures)
        if self._is_step_retryable(failed_step, step_exec_result, transaction):
            transaction.retry_count += 1
            logger.info(f"Retrying transient failure step '{failed_step.step_id}' (attempt {transaction.retry_count}/{transaction.max_retries})...")
            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.TASK_STARTED,
                    severity=AuditSeverity.INFO,
                    user_id=transaction.user_id,
                    plan_id=plan.plan_id,
                    message=f"Retrying step '{failed_step.step_id}' (attempt {transaction.retry_count}).",
                )

            # Retry step execution via TaskExecutor
            if task_executor:
                retry_step_res = task_executor.execute_step(failed_step, authenticated_user=authenticated_user)
                if retry_step_res.success:
                    self.record_checkpoint(transaction, failed_step, retry_step_res.action_result)
                    transaction.state = TransactionState.ACTIVE
                    logger.info(f"Retry SUCCESS for step '{failed_step.step_id}'. Resuming plan execution.")
                    return self._build_execution_result(transaction, plan, ExecutionState.RUNNING.value, "Step retry succeeded."), transaction

        # Check for Irreversible Actions
        if transaction.has_irreversible_actions():
            logger.warning(f"Transaction '{transaction.transaction_id}' contains IRREVERSIBLE actions. Rollback disabled.")
            transaction.recovery_state = RecoveryState.UNRECOVERABLE
            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.TASK_FAILED,
                    severity=AuditSeverity.WARNING,
                    user_id=transaction.user_id,
                    plan_id=plan.plan_id,
                    success=False,
                    message=f"Transaction unrecoverable due to irreversible steps executed.",
                )
            return self._build_execution_result(
                transaction, plan, ExecutionState.FAILED.value,
                f"Task failed at step '{failed_step.step_id}'. Transaction contains irreversible actions and cannot be rolled back."
            ), transaction

        # Check Reversible Checkpoints
        rev_chks = transaction.get_reversible_checkpoints()
        if not rev_chks:
            transaction.recovery_state = RecoveryState.UNRECOVERABLE
            return self._build_execution_result(transaction, plan, ExecutionState.FAILED.value, f"Task failed at step '{failed_step.step_id}'. No reversible steps to rollback."), transaction

        # Check Confirmation Requirement for Rollback
        if self.rollback_confirmation_required and rollback_approved_override is None:
            transaction.recovery_state = RecoveryState.CONFIRMATION_REQUIRED
            rollback_plan = TaskPlan(
                plan_id=f"rollback_{transaction.transaction_id}",
                original_request=f"Rollback transaction {transaction.transaction_id}",
                requires_confirmation=True,
            )
            req, conf_res = self.confirmation_manager.request_confirmation(
                plan=rollback_plan,
                authenticated_user=authenticated_user,
            )
            conf_msg = conf_res.reason or conf_res.summary if conf_res else "Rollback requires explicit user confirmation."
            logger.info(f"Rollback confirmation requested for {transaction.transaction_id}. Message: {conf_msg}")
            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.CONFIRMATION_REQUESTED,
                    severity=AuditSeverity.INFO,
                    user_id=transaction.user_id,
                    plan_id=plan.plan_id,
                    message=f"Rollback confirmation requested for transaction '{transaction.transaction_id}'.",
                )

            return self._build_execution_result(transaction, plan, ExecutionState.BLOCKED.value, f"Rollback confirmation required: {conf_msg}"), transaction

        # Check Rollback Approval
        approved = rollback_approved_override if rollback_approved_override is not None else True
        if not approved:
            transaction.recovery_state = RecoveryState.CANCELLED
            transaction.state = TransactionState.CANCELLED
            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.CONFIRMATION_REJECTED,
                    severity=AuditSeverity.WARNING,
                    user_id=transaction.user_id,
                    plan_id=plan.plan_id,
                    success=False,
                    message="Rollback confirmation rejected by user.",
                )
            return self._build_execution_result(transaction, plan, ExecutionState.CANCELLED.value, "Rollback rejected by user."), transaction

        # Execute Rollback via RollbackEngine
        transaction.recovery_state = RecoveryState.IN_PROGRESS
        ok, msg, count = self.rollback_engine.execute_rollback(transaction, rev_chks)

        if ok:
            transaction.state = TransactionState.ROLLED_BACK
            transaction.recovery_state = RecoveryState.RECOVERED
            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.TASK_COMPLETED,
                    severity=AuditSeverity.INFO,
                    user_id=transaction.user_id,
                    plan_id=plan.plan_id,
                    message=f"Transaction recovered via rollback: {msg}",
                )
            return self._build_execution_result(transaction, plan, "RECOVERED", f"Task failed at step '{failed_step.step_id}'. Rollback executed successfully ({count} steps)."), transaction
        else:
            if transaction.state == TransactionState.PARTIALLY_ROLLED_BACK:
                transaction.recovery_state = RecoveryState.PARTIALLY_ROLLED_BACK
            else:
                transaction.recovery_state = RecoveryState.UNRECOVERABLE

            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.TASK_FAILED,
                    severity=AuditSeverity.HIGH,
                    user_id=transaction.user_id,
                    plan_id=plan.plan_id,
                    success=False,
                    message=f"Rollback failed or partial: {msg}",
                )
            return self._build_execution_result(transaction, plan, str(transaction.state), f"Task recovery failed: {msg}"), transaction

    def _is_step_retryable(
        self,
        step: TaskStep,
        step_exec_result: StepExecutionResult,
        transaction: Transaction,
    ) -> bool:
        """
        Determines if step failure is transient and eligible for retry.
        """
        if transaction.retry_count >= transaction.max_retries:
            return False

        err_str = str(step_exec_result.error or "").upper()
        msg_str = str(step_exec_result.message or "").upper()

        transient_keywords = ["TIMEOUT", "TEMPORARY", "TRANSIENT", "BUSY", "TRY_AGAIN", "NETWORK_FLAKE"]
        return any(kw in err_str or kw in msg_str for kw in transient_keywords)

    def _build_execution_result(
        self,
        transaction: Transaction,
        plan: TaskPlan,
        state_str: str,
        message: str,
    ) -> ExecutionResult:
        """
        Helper constructing a structured ExecutionResult report.
        """
        return ExecutionResult(
            success=(state_str in ("RECOVERED", "COMPLETED")),
            state=state_str,
            plan_id=plan.plan_id if plan else "",
            original_request=plan.original_request if plan else "",
            total_steps=len(plan.steps) if plan else 0,
            completed_steps=len(transaction.checkpoints),
            failed_step_id=transaction.failed_step_id,
            message=message,
            started_at=transaction.started_at,
            completed_at=transaction.completed_at or time.time(),
            metadata=transaction.to_dict(),
        )
