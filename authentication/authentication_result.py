"""
AuthenticationResult dataclass for Part 17 — Multi-User Authentication & Authorization.
Encapsulates structured authentication verification decision output.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from authentication.authentication_state import AuthenticationState
from authentication.user_role import UserRole


@dataclass
class AuthenticationResult:
    """
    Structured result returned by AuthenticationManager.

    Attributes:
        success (bool): True if identity verification and authorization succeeded.
        state (str): Resulting AuthenticationState string.
        user_id (Optional[str]): Authenticated user ID.
        display_name (Optional[str]): Human-readable user display name.
        role (str): Role classification string.
        confidence (float): Identity verification confidence score (0.0 - 1.0).
        reason (str): Explanation for authentication decision.
        timestamp (float): Verification timestamp.
        metadata (Dict[str, Any]): Contextual metadata.
    """
    success: bool = False
    state: str = AuthenticationState.LOCKED.value
    user_id: Optional[str] = None
    display_name: Optional[str] = None
    role: str = UserRole.UNKNOWN.value
    confidence: float = 0.0
    reason: str = ""
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts AuthenticationResult to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "state": str(self.state),
            "user_id": self.user_id,
            "display_name": self.display_name,
            "role": str(self.role),
            "confidence": float(self.confidence),
            "reason": self.reason,
            "timestamp": float(self.timestamp),
            "metadata": dict(self.metadata),
        }
