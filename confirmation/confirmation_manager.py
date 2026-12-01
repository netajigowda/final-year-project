"""
ConfirmationManager for Part 18 — User Confirmation Manager.
Manages user confirmation requests, SHA-256 plan fingerprinting, user binding, replay protection,
expiration timeouts, and explicit approval processing.
PURE DECISION MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import time
import uuid
from typing import Any, Dict, Optional, Tuple
from assistant.assistant_intent import AssistantIntent
from authentication.user import User
from confirmation.confirmation_parser import ConfirmationResponseType, parse_confirmation_response
from confirmation.confirmation_request import ConfirmationRequest, calculate_plan_fingerprint
from confirmation.confirmation_result import ConfirmationResult
from confirmation.confirmation_state import ConfirmationState
from planner.task_plan import TaskPlan
from safety.plan_safety_gate import PlanSafetyGate
from safety.plan_validation_result import PlanValidationResult, PlanValidationStatus

logger = logging.getLogger("MultimodalControl")


class ConfirmationManager:
    """
    Manages explicit user confirmation requests and validation.
    """

    def __init__(
        self,
        timeout_seconds: float = 30.0,
        safety_gate: Optional[PlanSafetyGate] = None,
        time_provider: Optional[Any] = None,
        audit_logger: Optional[Any] = None,
    ):
        self.timeout_seconds: float = float(timeout_seconds)
        self.safety_gate: PlanSafetyGate = safety_gate or PlanSafetyGate()
        self._time_provider = time_provider or time.time
        self.audit_logger = audit_logger

        # confirmation_id -> ConfirmationRequest
        self._requests: Dict[str, ConfirmationRequest] = {}
        # user_id -> confirmation_id (latest active)
        self._active_user_requests: Dict[str, str] = {}

    def _now(self) -> float:
        return float(self._time_provider())

    def request_confirmation(
        self,
        plan: TaskPlan,
        authenticated_user: Optional[User],
        safety_result: Optional[PlanValidationResult] = None,
    ) -> Tuple[Optional[ConfirmationRequest], ConfirmationResult]:
        """
        Creates a new ConfirmationRequest for a TaskPlan after validating safety and user identity.
        """
        if authenticated_user is None or not authenticated_user.is_active or authenticated_user.role.is_unknown:
            return None, ConfirmationResult(
                success=False,
                state=ConfirmationState.INVALID.value,
                reason="Confirmation rejected: Authenticated user is missing, inactive, or unknown."
            )

        # Validate plan safety if safety_result not supplied
        val_res = safety_result or self.safety_gate.validate(plan)
        if not val_res.is_valid or not val_res.is_safe:
            return None, ConfirmationResult(
                success=False,
                state=ConfirmationState.INVALID.value,
                plan_id=plan.plan_id if plan else None,
                user_id=authenticated_user.user_id,
                reason=f"Confirmation rejected: Plan failed Safety Gate validation ({val_res.status}: {val_res.blocked_reason})."
            )

        # If plan does NOT require confirmation, do not create unnecessary request
        if not val_res.requires_confirmation and not plan.requires_confirmation:
            return None, ConfirmationResult(
                success=True,
                state=ConfirmationState.NONE.value,
                plan_id=plan.plan_id,
                plan_fingerprint=calculate_plan_fingerprint(plan),
                user_id=authenticated_user.user_id,
                requires_confirmation=False,
                summary=f"Plan '{plan.original_request}' is valid and safe for execution.",
                reason="Plan does not require explicit confirmation."
            )

        # Invalidate any prior active pending request for this user
        if authenticated_user.user_id in self._active_user_requests:
            prev_id = self._active_user_requests[authenticated_user.user_id]
            if prev_id in self._requests and self._requests[prev_id].state == ConfirmationState.PENDING.value:
                self._requests[prev_id].state = ConfirmationState.CANCELLED.value
                self._requests[prev_id].is_consumed = True

        cid = f"conf_{uuid.uuid4().hex[:8]}"
        fingerprint = calculate_plan_fingerprint(plan)
        now = self._now()
        expires = now + self.timeout_seconds

        summary = self._generate_summary(plan, val_res)

        req = ConfirmationRequest(
            confirmation_id=cid,
            plan_id=plan.plan_id,
            plan_fingerprint=fingerprint,
            user_id=authenticated_user.user_id,
            created_at=now,
            expires_at=expires,
            state=ConfirmationState.PENDING.value,
            summary=summary,
            risk_level=val_res.risk_level,
            step_count=plan.step_count(),
            requires_confirmation=True,
            is_consumed=False,
        )

        self._requests[cid] = req
        self._active_user_requests[authenticated_user.user_id] = cid

        logger.info(f"Created ConfirmationRequest '{cid}' for user '{authenticated_user.display_name}' | Plan '{plan.plan_id}'")

        res = ConfirmationResult(
            success=True,
            state=ConfirmationState.PENDING.value,
            confirmation_id=cid,
            plan_id=plan.plan_id,
            plan_fingerprint=fingerprint,
            user_id=authenticated_user.user_id,
            requires_confirmation=True,
            summary=summary,
            reason="Confirmation request created and pending user response.",
            timestamp=now
        )
        return req, res

    def process_user_response(
        self,
        response_text: str,
        user_id: str,
        plan: TaskPlan,
        confirmation_id: Optional[str] = None,
    ) -> ConfirmationResult:
        """
        Parses response_text and approves, rejects, or holds pending status.
        """
        cid = confirmation_id or self._active_user_requests.get(user_id)
        if not cid or cid not in self._requests:
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.NONE.value,
                user_id=user_id,
                reason="No active pending confirmation found for user."
            )

        resp_type = parse_confirmation_response(response_text)

        if resp_type == ConfirmationResponseType.APPROVE:
            return self.approve_confirmation(cid, user_id, plan)
        elif resp_type == ConfirmationResponseType.REJECT:
            return self.reject_confirmation(cid, user_id, plan)
        else:
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.PENDING.value,
                confirmation_id=cid,
                plan_id=plan.plan_id,
                user_id=user_id,
                requires_confirmation=True,
                reason=f"Response '{response_text}' is ambiguous. Confirmation remains PENDING."
            )

    def approve_confirmation(self, confirmation_id: str, user_id: str, plan: TaskPlan) -> ConfirmationResult:
        """
        Approves a pending confirmation request after verifying user binding, plan fingerprinting,
        expiration, and replay protection.
        """
        req = self._requests.get(confirmation_id)
        if not req:
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.NONE.value,
                confirmation_id=confirmation_id,
                user_id=user_id,
                reason="Confirmation request not found."
            )

        now = self._now()

        # Replay Protection
        if req.is_consumed:
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.INVALID.value,
                confirmation_id=confirmation_id,
                plan_id=plan.plan_id if plan else None,
                user_id=user_id,
                reason="Replay Protection: Confirmation request has already been consumed."
            )

        # User Binding Check
        if req.user_id != user_id:
            req.state = ConfirmationState.INVALID.value
            req.is_consumed = True
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.INVALID.value,
                confirmation_id=confirmation_id,
                user_id=user_id,
                reason=f"User Binding Mismatch: Confirmation belongs to user '{req.user_id}', not '{user_id}'."
            )

        # Expiration Check
        if req.is_expired(now):
            req.state = ConfirmationState.EXPIRED.value
            req.is_consumed = True
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.EXPIRED.value,
                confirmation_id=confirmation_id,
                user_id=user_id,
                reason="Confirmation request has expired."
            )

        # Plan Fingerprint Check
        if not plan or plan.plan_id != req.plan_id:
            req.state = ConfirmationState.INVALID.value
            req.is_consumed = True
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.INVALID.value,
                confirmation_id=confirmation_id,
                user_id=user_id,
                reason="Plan Substitution Detected: Plan ID does not match confirmation request."
            )

        current_fingerprint = calculate_plan_fingerprint(plan)
        if current_fingerprint != req.plan_fingerprint:
            req.state = ConfirmationState.INVALID.value
            req.is_consumed = True
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.INVALID.value,
                confirmation_id=confirmation_id,
                plan_id=plan.plan_id,
                plan_fingerprint=current_fingerprint,
                user_id=user_id,
                reason="Plan Fingerprint Mismatch: Plan structure was modified after confirmation creation."
            )

        # Approval Success
        req.state = ConfirmationState.APPROVED.value
        req.is_consumed = True

        logger.info(f"Approved Confirmation '{confirmation_id}' for user '{user_id}' | Plan '{plan.plan_id}'")

        return ConfirmationResult(
            success=True,
            state=ConfirmationState.APPROVED.value,
            confirmation_id=confirmation_id,
            plan_id=plan.plan_id,
            plan_fingerprint=req.plan_fingerprint,
            user_id=user_id,
            requires_confirmation=True,
            summary=req.summary,
            reason="Confirmation explicitly approved by authenticated user.",
            timestamp=now
        )

    def reject_confirmation(self, confirmation_id: str, user_id: str, plan: TaskPlan) -> ConfirmationResult:
        """
        Rejects a confirmation request.
        """
        req = self._requests.get(confirmation_id)
        if not req:
            return ConfirmationResult(
                success=False,
                state=ConfirmationState.NONE.value,
                confirmation_id=confirmation_id,
                user_id=user_id,
                reason="Confirmation request not found."
            )

        req.state = ConfirmationState.REJECTED.value
        req.is_consumed = True

        logger.info(f"Rejected Confirmation '{confirmation_id}' for user '{user_id}'")

        return ConfirmationResult(
            success=False,
            state=ConfirmationState.REJECTED.value,
            confirmation_id=confirmation_id,
            plan_id=plan.plan_id if plan else None,
            user_id=user_id,
            reason="User explicitly rejected confirmation request.",
            timestamp=self._now()
        )

    def cancel_confirmation(self, confirmation_id: str) -> None:
        if confirmation_id in self._requests:
            req = self._requests[confirmation_id]
            req.state = ConfirmationState.CANCELLED.value
            req.is_consumed = True

    def get_confirmation(self, confirmation_id: str) -> Optional[ConfirmationRequest]:
        return self._requests.get(confirmation_id)

    def validate_confirmation(self, confirmation_id: str, user_id: str, plan: TaskPlan) -> ConfirmationResult:
        """
        Inspects confirmation state without mutating approval state.
        """
        req = self._requests.get(confirmation_id)
        if not req:
            return ConfirmationResult(success=False, state=ConfirmationState.NONE.value, reason="Not found.")

        if req.state == ConfirmationState.APPROVED.value and req.user_id == user_id:
            current_fp = calculate_plan_fingerprint(plan)
            if current_fp == req.plan_fingerprint:
                return ConfirmationResult(
                    success=True,
                    state=ConfirmationState.APPROVED.value,
                    confirmation_id=confirmation_id,
                    plan_id=plan.plan_id,
                    plan_fingerprint=req.plan_fingerprint,
                    user_id=user_id,
                    requires_confirmation=True,
                    reason="Confirmation is valid and approved."
                )

        return ConfirmationResult(
            success=False,
            state=req.state,
            confirmation_id=confirmation_id,
            user_id=user_id,
            reason=f"Confirmation state is {req.state}."
        )

    def _generate_summary(self, plan: TaskPlan, safety_result: PlanValidationResult) -> str:
        """
        Generates a human-readable confirmation summary.
        """
        if safety_result.status == PlanValidationStatus.HIGH_RISK.value or safety_result.risk_level == "HIGH_RISK":
            return (
                f"This task '{plan.original_request}' involves high-risk system actions "
                f"({safety_result.status}). Explicit user confirmation is required to proceed."
            )
        return (
            f"This task '{plan.original_request}' contains state-modifying actions requiring confirmation. "
            f"Do you want to continue?"
        )
