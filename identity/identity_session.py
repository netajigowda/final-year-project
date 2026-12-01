"""
IdentitySession Model & Lifecycle Manager for Part 24 — Real User Identity Verification.
Tracks authenticated identity sessions, expiration, reverification status, and user switching invalidations.
PURE SESSION MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from authentication.user_role import UserRole
from identity.identity_definition import IdentityState


@dataclass
class IdentitySession:
    """
    Active identity session record representing current authenticated user context.
    """
    session_id: str = field(default_factory=lambda: f"sess_{uuid.uuid4().hex[:8]}")
    authenticated_user_id: Optional[str] = None
    display_name: Optional[str] = None
    role: UserRole = UserRole.UNKNOWN
    state: IdentityState = IdentityState.UNKNOWN
    verified_at: Optional[float] = None
    expires_at: Optional[float] = None
    confidence: float = 0.0
    verification_method: str = "BIOMETRIC_CV"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_valid(self, timeout_seconds: Optional[float] = None) -> bool:
        """
        Returns True ONLY if session state is VERIFIED, user_id is present, role is valid,
        and session has not expired.
        """
        if self.state != IdentityState.VERIFIED:
            return False

        if not self.authenticated_user_id or self.role.is_unknown:
            return False

        now = time.time()
        if self.expires_at and now >= self.expires_at:
            return False

        if timeout_seconds and self.verified_at and (now - self.verified_at) > timeout_seconds:
            return False

        return True

    def invalidate(self, target_state: IdentityState = IdentityState.EXPIRED) -> None:
        """
        Fails closed by invalidating current session state and clearing authenticated user data.
        """
        self.state = target_state
        self.authenticated_user_id = None
        self.display_name = None
        self.role = UserRole.UNKNOWN
        self.verified_at = None
        self.expires_at = None
        self.confidence = 0.0

    def update_session(
        self,
        user_id: str,
        display_name: str,
        role: UserRole,
        confidence: float,
        timeout_seconds: Optional[float] = 300.0,
        verification_method: str = "BIOMETRIC_CV",
    ) -> None:
        """
        Updates active session with verified identity details.
        """
        now = time.time()
        self.session_id = f"sess_{uuid.uuid4().hex[:8]}"
        self.authenticated_user_id = user_id
        self.display_name = display_name
        self.role = role
        self.state = IdentityState.VERIFIED
        self.confidence = confidence
        self.verified_at = now
        self.verification_method = verification_method
        self.expires_at = (now + timeout_seconds) if timeout_seconds else None

    def to_safe_dict(self) -> Dict[str, Any]:
        """
        Serializes session state to safe dictionary.
        """
        return {
            "session_id": self.session_id,
            "authenticated_user_id": self.authenticated_user_id,
            "display_name": self.display_name,
            "role": str(self.role),
            "state": str(self.state),
            "verified_at": self.verified_at,
            "expires_at": self.expires_at,
            "confidence": self.confidence,
            "verification_method": self.verification_method,
            "is_valid": self.is_valid(),
        }
