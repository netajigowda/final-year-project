"""
User Data Model for Part 17 — Multi-User Authentication & Authorization.
Encapsulates user identity metadata, role classification, and account status.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Union
from authentication.user_role import UserRole


@dataclass
class User:
    """
    Data model representing a registered user identity.

    Attributes:
        user_id (str): Unique identifier for user.
        display_name (str): Human-readable name or label.
        role (UserRole): Role classification ('OWNER', 'AUTHORIZED_USER', 'GUEST', 'UNKNOWN').
        is_active (bool): Active account status toggle.
        created_at (float): Account creation timestamp.
        metadata (Dict[str, Any]): Additional user metadata (no raw biometric images/audio).
    """
    user_id: str
    display_name: str
    role: UserRole = UserRole.UNKNOWN
    is_active: bool = True
    created_at: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if isinstance(self.role, str):
            try:
                self.role = UserRole(self.role.upper())
            except ValueError:
                self.role = UserRole.UNKNOWN

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts User to a JSON-serializable dictionary.
        """
        return {
            "user_id": self.user_id,
            "display_name": self.display_name,
            "role": str(self.role),
            "is_active": self.is_active,
            "created_at": self.created_at,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        """
        Instantiates a User object from a dictionary.
        """
        role_raw = data.get("role", "UNKNOWN")
        try:
            role = UserRole(str(role_raw).upper())
        except ValueError:
            role = UserRole.UNKNOWN

        return cls(
            user_id=data.get("user_id", ""),
            display_name=data.get("display_name", ""),
            role=role,
            is_active=data.get("is_active", True),
            created_at=data.get("created_at", time.time()),
            metadata=data.get("metadata", {}),
        )
