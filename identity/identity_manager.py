"""
IdentityManager Orchestrator for Part 25 — Real User Identity Verification.
Integrates real face recognition, liveness verification, enrollment, continuous monitoring,
and Part 17 AuthenticationManager security binding.
PURE MANAGEMENT MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import time
from typing import Any, Dict, List, Optional, Tuple, Union

from authentication.authentication_manager import AuthenticationManager
from authentication.authentication_state import AuthenticationState
from authentication.user import User
from authentication.user_role import UserRole
from audit.audit_event_type import AuditEventType
from audit.audit_severity import AuditSeverity
from identity.continuous_monitor import ContinuousIdentityMonitor
from identity.identity_definition import IdentityState, LivenessState
from identity.identity_enrollment import IdentityEnrollmentManager
from identity.identity_provider import BaseIdentityProvider, MockIdentityProvider, RealIdentityProvider
from identity.identity_record import IdentityRecord
from identity.identity_result import IdentityResult
from identity.identity_session import IdentitySession
from identity.identity_verifier import IdentityVerifier
from identity.liveness_detector import LivenessDetector

logger = logging.getLogger("MultimodalControl")


class IdentityManager:
    """
    Central Orchestration Gateway for Identity Verification in JARVIS Part 25.
    Connects IdentityVerifier, LivenessDetector, ContinuousIdentityMonitor, IdentityEnrollmentManager,
    and IdentitySession with Part 17 AuthenticationManager & AuthorizationManager.
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        provider: Optional[BaseIdentityProvider] = None,
        auth_manager: Optional[AuthenticationManager] = None,
        audit_logger: Optional[Any] = None,
    ):
        self.config = config or {}
        id_cfg = self.config.get("identity", {})

        self.enabled: bool = bool(id_cfg.get("enabled", True))
        self.min_confidence: float = float(id_cfg.get("min_confidence", 0.70))
        self.session_timeout_seconds: float = float(id_cfg.get("session_timeout_seconds", 300.0))
        self.verification_timeout_seconds: float = float(id_cfg.get("verification_timeout_seconds", 5.0))
        self.require_liveness: bool = bool(id_cfg.get("require_liveness", True))
        self.real_identity_verification_enabled: bool = bool(id_cfg.get("real_identity_verification_enabled", True))
        self.continuous_verification_interval_seconds: float = float(id_cfg.get("continuous_verification_interval_seconds", 1.0))
        self.identity_loss_timeout_seconds: float = float(id_cfg.get("identity_loss_timeout_seconds", 2.0))

        self.audit_logger: Optional[Any] = audit_logger

        # Setup Provider
        if provider:
            self.provider: BaseIdentityProvider = provider
        elif self.real_identity_verification_enabled:
            self.provider = RealIdentityProvider(config=id_cfg)
        else:
            self.provider = MockIdentityProvider()

        self.liveness_detector = LivenessDetector(enabled=self.require_liveness)
        self.verifier = IdentityVerifier(
            provider=self.provider,
            min_confidence=self.min_confidence,
            verification_timeout_seconds=self.verification_timeout_seconds,
            require_liveness=self.require_liveness,
            liveness_detector=self.liveness_detector,
        )
        self.enrollment_manager = IdentityEnrollmentManager(provider=self.provider)
        self.session = IdentitySession()

        # Part 17 AuthenticationManager Integration
        self.auth_manager: AuthenticationManager = auth_manager or AuthenticationManager(
            min_confidence=self.min_confidence,
            session_timeout_seconds=self.session_timeout_seconds,
        )

        # Continuous Monitoring Engine
        self.continuous_monitor = ContinuousIdentityMonitor(
            identity_manager=self,
            interval_seconds=self.continuous_verification_interval_seconds,
            identity_loss_timeout_seconds=self.identity_loss_timeout_seconds,
            require_liveness=self.require_liveness,
            audit_logger=self.audit_logger,
        )

        logger.info(f"IdentityManager initialized | enabled={self.enabled}, provider={self.provider.__class__.__name__}, min_confidence={self.min_confidence}.")

    def register_owner(self, user_id: str, display_name: str, template_input: Optional[Any] = None) -> Tuple[bool, str]:
        """
        Initial system owner identity enrollment.
        """
        if not self.enabled:
            return False, "IdentityManager is disabled."

        record = IdentityRecord(
            user_id=user_id,
            display_name=display_name,
            role=UserRole.OWNER,
            enabled=True,
            verification_enabled=True,
        )
        ok = self.provider.register_record(record, template_input=template_input)
        if not ok:
            return False, f"Failed to register owner identity for '{user_id}'."

        # Bind to Part 17 AuthManager
        self.auth_manager.register_owner(user_id, display_name)
        logger.info(f"IdentityManager registered Owner '{display_name}' ({user_id}).")

        if self.audit_logger:
            self.audit_logger.log_event(
                event_type=AuditEventType.AUTHENTICATION_SUCCESS,
                severity=AuditSeverity.INFO,
                user_id=user_id,
                user_role=UserRole.OWNER,
                message=f"Registered Owner '{display_name}'.",
            )

        return True, f"Owner '{display_name}' identity registered successfully."

    def enroll_user(
        self,
        requestor: Optional[User],
        user_id: str,
        display_name: str,
        role: UserRole = UserRole.AUTHORIZED_USER,
        template_input: Optional[Any] = None,
    ) -> Tuple[bool, str]:
        """
        Owner-only identity enrollment for secondary users (AUTHORIZED_USER, GUEST).
        """
        if not self.enabled:
            return False, "IdentityManager is disabled."

        # Verify requestor is authenticated owner
        active_req = requestor or self.get_active_user()
        ok, msg, rec = self.enrollment_manager.enroll_identity(
            requestor=active_req,
            new_user_id=user_id,
            display_name=display_name,
            target_role=role,
            template_input=template_input,
        )
        if not ok:
            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.SECURITY_POLICY_VIOLATION,
                    severity=AuditSeverity.WARNING,
                    user_id=active_req.user_id if active_req else None,
                    user_role=active_req.role if active_req else UserRole.UNKNOWN,
                    success=False,
                    message=f"Enrollment rejected: {msg}",
                )
            return False, msg

        # Bind user to Part 17 AuthManager
        self.auth_manager.register_user(
            user_id=user_id,
            display_name=display_name,
            role=role,
            requestor_user_id=active_req.user_id if active_req else None,
        )

        if self.audit_logger:
            self.audit_logger.log_event(
                event_type=AuditEventType.AUTHENTICATION_SUCCESS,
                severity=AuditSeverity.INFO,
                user_id=user_id,
                user_role=role,
                message=f"Enrolled secondary user '{display_name}' ({user_id}) with role {role}.",
            )

        return True, msg

    def verify_current_user(self, visual_input: Any) -> IdentityResult:
        """
        Verifies current user identity against camera/visual input.
        Updates active IdentitySession and synchronizes Part 17 AuthenticationManager.
        Fails closed on any rejection, error, or low confidence match.
        """
        if not self.enabled:
            self.session.invalidate(target_state=IdentityState.ERROR)
            self.auth_manager.logout()
            return IdentityResult(
                success=False,
                state=IdentityState.ERROR.value,
                role=UserRole.UNKNOWN.value,
                message="IdentityManager is disabled in config.",
                error="IDENTITY_DISABLED"
            )

        res: IdentityResult = self.verifier.verify_identity(visual_input)

        if not res.success or res.state != IdentityState.VERIFIED.value:
            # FAIL CLOSED: Invalidate identity session & Part 17 auth session
            self.session.invalidate(target_state=IdentityState(res.state) if res.state in IdentityState.__members__ else IdentityState.REJECTED)
            self.auth_manager.logout()
            logger.warning(f"IdentityManager verification FAILED closed: {res.message}")

            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.AUTHENTICATION_FAILURE,
                    severity=AuditSeverity.WARNING,
                    user_id=res.user_id,
                    user_role=res.role,
                    success=False,
                    message=f"Identity verification failed: {res.message}",
                )

            return res

        # Ensure resolved role is valid UserRole
        role_enum = UserRole.UNKNOWN
        try:
            role_enum = UserRole(res.role)
        except ValueError:
            role_enum = UserRole.UNKNOWN

        if role_enum.is_unknown:
            self.session.invalidate(target_state=IdentityState.REJECTED)
            self.auth_manager.logout()
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                message=f"Invalid or UNKNOWN role '{res.role}' for user '{res.user_id}'.",
                error="INVALID_ROLE"
            )

        # Synchronize Part 17 User record
        auth_user = self.auth_manager.get_user(res.user_id)
        if not auth_user:
            # Register user in auth_manager if present in identity provider
            auth_user = User(user_id=res.user_id, display_name=res.display_name or res.user_id, role=role_enum, is_active=True)
            self.auth_manager._users[res.user_id] = auth_user

        if not auth_user.is_active:
            self.session.invalidate(target_state=IdentityState.REJECTED)
            self.auth_manager.logout()
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                user_id=auth_user.user_id,
                display_name=auth_user.display_name,
                role=UserRole.UNKNOWN.value,
                confidence=res.confidence,
                message=f"User account '{auth_user.display_name}' is disabled.",
                error="ACCOUNT_DISABLED"
            )

        # Verification & Session Success
        self.session.update_session(
            user_id=auth_user.user_id,
            display_name=auth_user.display_name,
            role=auth_user.role,
            confidence=res.confidence,
            timeout_seconds=self.session_timeout_seconds,
        )

        # Set Part 17 AuthenticationManager session
        self.auth_manager._state = AuthenticationState.AUTHENTICATED
        self.auth_manager._current_user = auth_user
        self.auth_manager._last_auth_time = time.time()

        logger.info(f"IdentityManager SUCCESS: Verified user '{auth_user.display_name}' ({auth_user.user_id}) as {auth_user.role}.")

        if self.audit_logger:
            self.audit_logger.log_event(
                event_type=AuditEventType.AUTHENTICATION_SUCCESS,
                severity=AuditSeverity.INFO,
                user_id=auth_user.user_id,
                user_role=auth_user.role,
                message=f"Verified identity for '{auth_user.display_name}' ({auth_user.role}).",
            )

        return res

    def user_switch(self, visual_input: Any) -> IdentityResult:
        """
        Handles seamless user switching when camera visual input detects a different identity.
        Invalidates previous session and applies new user's role permissions if verified.
        """
        prev_user_id = self.session.authenticated_user_id

        # Invalidate current session first
        self.session.invalidate(target_state=IdentityState.VERIFYING)
        self.auth_manager.logout()

        res = self.verify_current_user(visual_input)
        if res.success and res.user_id != prev_user_id:
            logger.info(f"User switch COMPLETED: Switched from '{prev_user_id}' to '{res.user_id}' ({res.role}).")
            if self.audit_logger:
                self.audit_logger.log_event(
                    event_type=AuditEventType.AUTHENTICATION_SUCCESS,
                    severity=AuditSeverity.INFO,
                    user_id=res.user_id,
                    user_role=res.role,
                    message=f"Switched identity session from '{prev_user_id}' to '{res.user_id}'.",
                )

        return res

    def reverify(self, visual_input: Any) -> IdentityResult:
        """
        Re-authenticates current identity session.
        """
        return self.verify_current_user(visual_input)

    def get_active_user(self) -> Optional[User]:
        """
        Resolves current canonical authenticated User for security binding to AuthorizationManager.
        Returns None if session is expired, unauthenticated, low-confidence, or invalid.
        """
        if not self.enabled or not self.session.is_valid(timeout_seconds=self.session_timeout_seconds):
            return None

        user_id = self.session.authenticated_user_id
        if not user_id:
            return None

        user = self.auth_manager.get_user(user_id)
        if user and user.is_active and not user.role.is_unknown:
            return user
        return None

    def logout(self) -> None:
        """
        Logs out active identity session and locks Part 17 AuthManager.
        """
        active_uid = self.session.authenticated_user_id
        active_role = str(self.session.role)

        self.session.invalidate(target_state=IdentityState.UNKNOWN)
        self.auth_manager.logout()

        if self.audit_logger and active_uid:
            self.audit_logger.log_event(
                event_type=AuditEventType.AUTHENTICATION_EXPIRED,
                severity=AuditSeverity.INFO,
                user_id=active_uid,
                user_role=active_role,
                message="User explicitly logged out.",
            )

        logger.info("IdentityManager session logged out and locked.")
