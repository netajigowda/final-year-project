"""
IdentityResult Data Model for Part 24 — Real User Identity Verification.
Defines structured outcome container for identity verification decisions.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from identity.identity_definition import IdentityState, LivenessState


@dataclass
class IdentityResult:
    """
    Structured outcome returned by IdentityVerifier and IdentityProvider.
    """
    success: bool
    state: str
    user_id: Optional[str] = None
    display_name: Optional[str] = None
    role: str = "UNKNOWN"
    confidence: float = 0.0
    liveness_state: str = LivenessState.NOT_IMPLEMENTED.value
    message: str = ""
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes IdentityResult into a safe dictionary without raw biometric data.
        """
        return {
            "success": self.success,
            "state": str(self.state),
            "user_id": self.user_id,
            "display_name": self.display_name,
            "role": str(self.role),
            "confidence": self.confidence,
            "liveness_state": str(self.liveness_state),
            "message": self.message,
            "error": self.error,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }
