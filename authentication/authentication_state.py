"""
AuthenticationState Enum for Part 17 — Multi-User Authentication & Authorization.
Defines session security state transitions.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum


class AuthenticationState(Enum):
    """
    Session security state enumeration.
    """
    LOCKED = "LOCKED"
    AUTHENTICATING = "AUTHENTICATING"
    AUTHENTICATED = "AUTHENTICATED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    ERROR = "ERROR"

    def __str__(self) -> str:
        return self.value
