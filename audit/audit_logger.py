"""
AuditLogger Facade for Part 24 — Security Audit Logging & Event Monitoring.
Provides thread-safe logging entry points, metadata sanitization, and fail-closed safety semantics.
PURE AUDIT ENGINE ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import time
from typing import Any, Dict, Optional, Set, Union

from authentication.user_role import UserRole
from audit.audit_event import AuditEvent
from audit.audit_event_type import AuditEventType
from audit.audit_result import AuditLogResult
from audit.audit_severity import AuditSeverity
from audit.audit_store import AuditStore

logger = logging.getLogger("MultimodalControl")

# Blacklisted metadata keys containing sensitive credentials/biometrics
SENSITIVE_KEYS: Set[str] = {
    "password",
    "passcode",
    "secret",
    "token",
    "access_token",
    "refresh_token",
    "auth_token",
    "cookie",
    "session_token",
    "private_key",
    "api_key",
    "raw_embedding",
    "raw_biometric",
    "template_data",
    "webcam_frame",
    "voice_audio",
    "file_contents",
}


class AuditLogger:
    """
    Central Thread-Safe Audit Logger enforcing sanitization and fail-closed logging.
    """

    def __init__(self, store: Optional[AuditStore] = None):
        self.store: AuditStore = store or AuditStore()

    def sanitize_metadata(self, metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Sanitizes metadata dictionary by stripping sensitive keys, raw credentials, and biometric templates.
        """
        if not metadata:
            return {}

        clean_meta: Dict[str, Any] = {}
        for key, val in metadata.items():
            key_lower = str(key).lower()
            if any(s_key in key_lower for s_key in SENSITIVE_KEYS):
                clean_meta[key] = "[REDACTED_SENSITIVE_DATA]"
            elif isinstance(val, dict):
                clean_meta[key] = self.sanitize_metadata(val)
            elif isinstance(val, (list, tuple)) and len(val) > 50 and isinstance(val[0], float):
                # Potential raw vector / embedding
                clean_meta[key] = "[REDACTED_NUMERICAL_VECTOR]"
            else:
                clean_meta[key] = val

        return clean_meta

    def sanitize_message(self, message: str) -> str:
        """
        Sanitizes text messages to prevent accidental credential leakage in log strings.
        """
        if not message:
            return ""

        clean_msg = str(message)
        # Redact obvious token/key patterns
        for s_keyword in ("password=", "token=", "secret=", "api_key="):
            if s_keyword in clean_msg.lower():
                clean_msg = f"[REDACTED_MESSAGE_CONTAINING_{s_keyword.upper()[:6]}]"
                break

        return clean_msg

    def log_event(
        self,
        event_type: Union[AuditEventType, str],
        severity: Union[AuditSeverity, str] = AuditSeverity.INFO,
        user_id: Optional[str] = None,
        user_role: Optional[Union[UserRole, str]] = None,
        intent: Optional[str] = None,
        task_id: Optional[str] = None,
        plan_id: Optional[str] = None,
        action_name: Optional[str] = None,
        controller: Optional[str] = None,
        success: bool = True,
        message: str = "",
        correlation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLogResult:
        """
        Main log dispatcher. Construct AuditEvent, sanitize payload, and append to AuditStore.
        FAIL-CLOSED SAFETY:
        Logging errors are caught and logged separately to prevent crashing calling pipelines.
        """
        try:
            ev_type_str = str(event_type.value if isinstance(event_type, AuditEventType) else event_type).upper()
            sev_str = str(severity.value if isinstance(severity, AuditSeverity) else severity).upper()
            role_str = str(user_role.value if isinstance(user_role, UserRole) else (user_role or "UNKNOWN")).upper()

            clean_msg = self.sanitize_message(message)
            clean_meta = self.sanitize_metadata(metadata)

            event = AuditEvent(
                timestamp=time.time(),
                event_type=ev_type_str,
                severity=sev_str,
                user_id=user_id,
                user_role=role_str,
                intent=intent,
                task_id=task_id,
                plan_id=plan_id,
                action_name=action_name,
                controller=controller,
                success=success,
                message=clean_msg,
                correlation_id=correlation_id,
                metadata=clean_meta,
            )

            ok, logged_evt = self.store.append_event(event)

            if not ok:
                logger.error(f"AuditLogger store append failed for event '{event.event_id}'.")
                return AuditLogResult(
                    success=False,
                    event_id=event.event_id,
                    event_type=ev_type_str,
                    severity=sev_str,
                    message="Failed to append audit event to storage.",
                    error="STORE_APPEND_FAILED"
                )

            logger.info(f"AUDIT LOGGED [{sev_str}] {ev_type_str} | user={user_id or 'NONE'} | intent={intent or 'NONE'} | msg='{clean_msg}'")

            return AuditLogResult(
                success=True,
                event_id=logged_evt.event_id,
                event_type=logged_evt.event_type,
                severity=logged_evt.severity,
                hash=logged_evt.hash,
                message="Audit event logged successfully.",
            )

        except Exception as e:
            logger.error(f"AuditLogger exception during log_event: {e}")
            return AuditLogResult(
                success=False,
                event_type=str(event_type),
                severity=str(severity),
                message="Audit logger encountered internal exception.",
                error=str(e),
            )

    # Convenience Loggers for System Components
    def log_authentication(self, success: bool, user_id: Optional[str], role: str, message: str, correlation_id: Optional[str] = None) -> AuditLogResult:
        ev_type = AuditEventType.AUTHENTICATION_SUCCESS if success else AuditEventType.AUTHENTICATION_FAILURE
        severity = AuditSeverity.INFO if success else AuditSeverity.WARNING
        return self.log_event(
            event_type=ev_type,
            severity=severity,
            user_id=user_id,
            user_role=role,
            success=success,
            message=message,
            correlation_id=correlation_id,
            controller="AuthenticationManager"
        )

    def log_authorization(self, allowed: bool, user_id: Optional[str], role: str, intent: str, message: str, correlation_id: Optional[str] = None) -> AuditLogResult:
        ev_type = AuditEventType.AUTHORIZATION_ALLOWED if allowed else AuditEventType.AUTHORIZATION_DENIED
        severity = AuditSeverity.INFO if allowed else AuditSeverity.WARNING
        return self.log_event(
            event_type=ev_type,
            severity=severity,
            user_id=user_id,
            user_role=role,
            intent=intent,
            success=allowed,
            message=message,
            correlation_id=correlation_id,
            controller="AuthorizationManager"
        )

    def log_safety(self, passed: bool, plan_id: str, risk_level: str, message: str, correlation_id: Optional[str] = None) -> AuditLogResult:
        ev_type = AuditEventType.SAFETY_VALIDATION_PASSED if passed else AuditEventType.SAFETY_VALIDATION_FAILED
        severity = AuditSeverity.INFO if passed else (AuditSeverity.HIGH if risk_level == "HIGH_RISK" else AuditSeverity.WARNING)
        return self.log_event(
            event_type=ev_type,
            severity=severity,
            plan_id=plan_id,
            success=passed,
            message=message,
            correlation_id=correlation_id,
            controller="PlanSafetyGate",
            metadata={"risk_level": risk_level}
        )

    def log_confirmation(self, status: str, user_id: str, plan_id: str, message: str, correlation_id: Optional[str] = None) -> AuditLogResult:
        mapping = {
            "REQUESTED": (AuditEventType.CONFIRMATION_REQUESTED, AuditSeverity.INFO, True),
            "APPROVED": (AuditEventType.CONFIRMATION_APPROVED, AuditSeverity.INFO, True),
            "REJECTED": (AuditEventType.CONFIRMATION_REJECTED, AuditSeverity.WARNING, False),
            "EXPIRED": (AuditEventType.CONFIRMATION_EXPIRED, AuditSeverity.WARNING, False),
            "INVALID": (AuditEventType.CONFIRMATION_INVALID, AuditSeverity.WARNING, False),
        }
        ev_type, severity, success = mapping.get(status.upper(), (AuditEventType.CONFIRMATION_REQUESTED, AuditSeverity.INFO, True))
        return self.log_event(
            event_type=ev_type,
            severity=severity,
            user_id=user_id,
            plan_id=plan_id,
            success=success,
            message=message,
            correlation_id=correlation_id,
            controller="ConfirmationManager"
        )

    def log_execution(self, status: str, plan_id: str, message: str, correlation_id: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> AuditLogResult:
        mapping = {
            "STARTED": (AuditEventType.TASK_STARTED, AuditSeverity.INFO, True),
            "COMPLETED": (AuditEventType.TASK_COMPLETED, AuditSeverity.INFO, True),
            "FAILED": (AuditEventType.TASK_FAILED, AuditSeverity.HIGH, False),
            "PARTIALLY_COMPLETED": (AuditEventType.TASK_PARTIALLY_COMPLETED, AuditSeverity.WARNING, False),
            "CANCELLED": (AuditEventType.TASK_CANCELLED, AuditSeverity.WARNING, False),
            "EMERGENCY_STOP": (AuditEventType.EMERGENCY_STOP, AuditSeverity.CRITICAL, False),
        }
        ev_type, severity, success = mapping.get(status.upper(), (AuditEventType.TASK_STARTED, AuditSeverity.INFO, True))
        return self.log_event(
            event_type=ev_type,
            severity=severity,
            plan_id=plan_id,
            success=success,
            message=message,
            correlation_id=correlation_id,
            controller="TaskExecutor",
            metadata=metadata
        )

    def log_action(self, action_name: str, status: str, message: str, correlation_id: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> AuditLogResult:
        mapping = {
            "ALLOWED": (AuditEventType.ACTION_ALLOWED, AuditSeverity.INFO, True),
            "BLOCKED": (AuditEventType.ACTION_BLOCKED, AuditSeverity.WARNING, False),
            "EXECUTED": (AuditEventType.ACTION_EXECUTED, AuditSeverity.INFO, True),
            "FAILED": (AuditEventType.ACTION_FAILED, AuditSeverity.HIGH, False),
        }
        ev_type, severity, success = mapping.get(status.upper(), (AuditEventType.ACTION_EXECUTED, AuditSeverity.INFO, True))
        return self.log_event(
            event_type=ev_type,
            severity=severity,
            action_name=action_name,
            success=success,
            message=message,
            correlation_id=correlation_id,
            controller="ActionExecutor",
            metadata=metadata
        )
