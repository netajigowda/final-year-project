"""
IdentityRecord Data Model for Part 24 — Real User Identity Verification.
Defines non-sensitive user identity metadata and isolated biometric template representations.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from authentication.user_role import UserRole


@dataclass
class IdentityRecord:
    """
    Structured metadata container representing a registered user identity.
    Isolates biometric template data from general metadata and logging.
    """
    user_id: str
    display_name: str
    role: UserRole
    enabled: bool = True
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    verification_enabled: bool = True
    template_hash: Optional[str] = None
    template_data: Optional[Dict[str, Any]] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_safe_dict(self) -> Dict[str, Any]:
        """
        Returns JSON-serializable dictionary containing ONLY non-sensitive metadata.
        EXCLUDES raw biometric template embeddings and sensitive template data.
        """
        return {
            "user_id": self.user_id,
            "display_name": self.display_name,
            "role": str(self.role),
            "enabled": self.enabled,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "verification_enabled": self.verification_enabled,
            "metadata": dict(self.metadata),
        }
