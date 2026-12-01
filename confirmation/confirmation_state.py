"""
ConfirmationState Enum for Part 18 — User Confirmation Manager.
Defines explicit confirmation lifecycle states.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum


class ConfirmationState(Enum):
    """
    Confirmation request lifecycle state enum.
    """
    NONE = "NONE"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    INVALID = "INVALID"

    def __str__(self) -> str:
        return self.value
