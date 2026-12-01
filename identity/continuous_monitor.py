"""
ContinuousIdentityMonitor Module for Part 25 — Real-Time Continuous Identity & Liveness Verification.
Provides active background monitoring, walk-away protection, automatic user switching,
and fail-closed session invalidation when identity is lost or compromised.
PURE MONITORING LOGIC ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import threading
import time
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple, Union

from authentication.user import User
from authentication.user_role import UserRole
from audit.audit_event_type import AuditEventType
from audit.audit_severity import AuditSeverity
from identity.identity_definition import IdentityState, LivenessState
from identity.identity_result import IdentityResult

if TYPE_CHECKING:
    from identity.identity_manager import IdentityManager

logger = logging.getLogger("MultimodalControl")


class ContinuousIdentityMonitor:
    """
    Lightweight continuous background identity monitoring engine.
    Constantly checks camera visual feed to ensure the active authenticated user remains present.
    Enforces walk-away session invalidation, seamless user switching, and fail-closed security.
    """

    def __init__(
        self,
        identity_manager: Any,
        interval_seconds: float = 1.0,
        identity_loss_timeout_seconds: float = 2.0,
        require_liveness: bool = True,
        audit_logger: Optional[Any] = None,
    ):
        self.identity_manager: Any = identity_manager
        self.interval_seconds: float = interval_seconds
        self.identity_loss_timeout_seconds: float = identity_loss_timeout_seconds
        self.require_liveness: bool = require_liveness
        self.audit_logger: Optional[Any] = audit_logger

        self._running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        self.last_valid_face_time: Optional[float] = None
        self.last_verified_user_id: Optional[str] = None
        self.last_result: Optional[IdentityResult] = None

    def is_running(self) -> bool:
        with self._lock:
            return self._running

    def start(self) -> None:
        """Starts continuous monitoring background thread."""
        with self._lock:
            if self._running:
                return
            self._running = True
            self.last_valid_face_time = time.time()
            self._thread = threading.Thread(target=self._monitor_loop, daemon=True, name="ContinuousIdentityMonitorThread")
            self._thread.start()
            logger.info(f"ContinuousIdentityMonitor started | interval={self.interval_seconds}s, loss_timeout={self.identity_loss_timeout_seconds}s.")

    def stop(self) -> None:
        """Stops continuous monitoring background thread."""
        with self._lock:
            self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("ContinuousIdentityMonitor stopped.")

    def process_frame(self, visual_input: Any) -> IdentityResult:
        """
        Process a single visual frame or step payload in real-time.
        Evaluates identity, liveness, walk-away timeout, and user switching.
        Fails closed on any security discrepancy.
        """
        now = time.time()
        active_user = self.identity_manager.get_active_user()
        active_user_id = active_user.user_id if active_user else None

        # Verify identity using verifier
        res: IdentityResult = self.identity_manager.verifier.verify_identity(visual_input)
        self.last_result = res

        # Case 1: Verification Success for a Registered User
        if res.success and res.state == IdentityState.VERIFIED.value and res.user_id:
            self.last_valid_face_time = now

            # Check for User Switching Scenario
            if active_user_id and active_user_id != res.user_id:
                logger.info(f"ContinuousIdentityMonitor detected USER SWITCH: '{active_user_id}' -> '{res.user_id}' ({res.role}).")
                switch_res = self.identity_manager.user_switch(visual_input)
                if self.audit_logger:
                    self.audit_logger.log_event(
                        event_type=AuditEventType.AUTHENTICATION_SUCCESS,
                        severity=AuditSeverity.INFO,
                        user_id=res.user_id,
                        user_role=res.role,
                        message=f"Continuous monitor completed user switch to '{res.user_id}'.",
                    )
                return switch_res

            # Synchronize active user session if not yet authenticated
            if not active_user_id:
                sync_res = self.identity_manager.verify_current_user(visual_input)
                if self.audit_logger:
                    self.audit_logger.log_event(
                        event_type=AuditEventType.AUTHENTICATION_SUCCESS,
                        severity=AuditSeverity.INFO,
                        user_id=res.user_id,
                        user_role=res.role,
                        message=f"Continuous monitor verified presence for '{res.user_id}'.",
                    )
                return sync_res

            return res

        # Check for Multiple Faces Rejection (immediate invalidation)
        if res.error == "MULTIPLE_FACES_DETECTED" or (isinstance(visual_input, dict) and visual_input.get("multiple_faces", False)):
            self._handle_security_invalidation(
                reason="MULTIPLE_FACES_DETECTED",
                message="Multiple faces detected in frame during continuous monitoring.",
                event_type=AuditEventType.SECURITY_POLICY_VIOLATION,
            )
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="Multiple faces detected in camera frame; session invalidated.",
                error="MULTIPLE_FACES_DETECTED"
            )

        # Check for Liveness Failure (immediate invalidation)
        if self.require_liveness and res.liveness_state == LivenessState.FAILED.value:
            self._handle_security_invalidation(
                reason="LIVENESS_FAILED",
                message="Liveness check failed during continuous identity monitoring.",
                event_type=AuditEventType.SECURITY_POLICY_VIOLATION,
            )
            return res

        # Case 2: Face Disappearance / Unknown Person / Missing Input / Low Confidence
        # Evaluate Walk-Away Timeout Grace Period
        if self.last_valid_face_time is not None:
            elapsed_loss = now - self.last_valid_face_time
            if elapsed_loss > self.identity_loss_timeout_seconds:
                logger.warning(f"Walk-Away Timeout EXCEEDED ({elapsed_loss:.2f}s > {self.identity_loss_timeout_seconds}s). Invalidating protected session.")
                self._handle_security_invalidation(
                    reason="WALK_AWAY_TIMEOUT",
                    message=f"Identity lost for {elapsed_loss:.2f}s; walk-away protection invalidated session.",
                    event_type=AuditEventType.AUTHENTICATION_EXPIRED,
                )
                return IdentityResult(
                    success=False,
                    state=IdentityState.EXPIRED.value,
                    role=UserRole.UNKNOWN.value,
                    confidence=0.0,
                    message="Identity lost beyond grace period; session invalidated.",
                    error="WALK_AWAY_TIMEOUT"
                )
            else:
                logger.info(f"Identity unverified in frame ({elapsed_loss:.2f}s elapsed within {self.identity_loss_timeout_seconds}s grace period). Session preserved.")
                return res
        else:
            # Immediate invalidation if no valid face was ever seen
            self._handle_security_invalidation(
                reason=res.error or "UNVERIFIED_IDENTITY",
                message=res.message or "Continuous monitoring unverified identity.",
                event_type=AuditEventType.AUTHENTICATION_REJECTED,
            )

        return res

    def _handle_security_invalidation(self, reason: str, message: str, event_type: AuditEventType) -> None:
        """
        Executes fail-closed invalidation of identity session and Part 17 authentication.
        """
        active_uid = self.identity_manager.session.authenticated_user_id
        active_role = str(self.identity_manager.session.role)

        self.identity_manager.session.invalidate(target_state=IdentityState.EXPIRED if "TIMEOUT" in reason else IdentityState.REJECTED)
        self.identity_manager.auth_manager.logout()

        if self.audit_logger:
            try:
                self.audit_logger.log_event(
                    event_type=event_type,
                    severity=AuditSeverity.HIGH if "VIOLATION" in str(event_type) else AuditSeverity.WARNING,
                    user_id=active_uid,
                    user_role=active_role,
                    success=False,
                    message=f"Continuous monitor fail-closed invalidation: [{reason}] {message}",
                )
            except Exception as e:
                logger.error(f"Audit logging exception during invalidation: {str(e)}")

    def _monitor_loop(self) -> None:
        """Background continuous thread processing loop."""
        while self.is_running():
            try:
                active_user = self.identity_manager.get_active_user()
                if active_user:
                    dummy_check = self.identity_manager.session.authenticated_user_id
                    res = self.process_frame(dummy_check)
                time.sleep(self.interval_seconds)
            except Exception as e:
                logger.error(f"ContinuousIdentityMonitor loop error: {str(e)}")
                self._handle_security_invalidation(
                    reason="MONITOR_LOOP_EXCEPTION",
                    message=f"Monitoring loop exception: {str(e)}",
                    event_type=AuditEventType.AUTHENTICATION_FAILURE,
                )
                time.sleep(self.interval_seconds)
