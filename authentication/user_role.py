"""
UserRole Enum Definition for Part 17 — Multi-User Authentication & Authorization.
Defines role classifications and permission scopes for assistant access.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum


class UserRole(Enum):
    """
    User role classification enum.
    """
    OWNER = "OWNER"
    AUTHORIZED_USER = "AUTHORIZED_USER"
    GUEST = "GUEST"
    UNKNOWN = "UNKNOWN"

    def __str__(self) -> str:
        return self.value

    @property
    def is_owner(self) -> bool:
        return self == UserRole.OWNER

    @property
    def is_authorized_user(self) -> bool:
        return self in (UserRole.OWNER, UserRole.AUTHORIZED_USER)

    @property
    def is_guest(self) -> bool:
        return self == UserRole.GUEST

    @property
    def is_unknown(self) -> bool:
        return self == UserRole.UNKNOWN
