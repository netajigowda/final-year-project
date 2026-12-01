"""
IdentityDefinition module for Part 24 — Real User Identity Verification.
Defines explicit state enums for identity verification and anti-spoofing liveness states.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum


class IdentityState(Enum):
    """
    Explicit status classifications for identity verification workflows.
    """
    UNKNOWN = "UNKNOWN"
    DETECTING = "DETECTING"
    VERIFYING = "VERIFYING"
    VERIFIED = "VERIFIED"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    ERROR = "ERROR"

    def __str__(self) -> str:
        return self.value


class LivenessState(Enum):
    """
    Anti-spoofing liveness status classifications.
    Exposes explicit capability state without false biometric protection claims.
    """
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    SUPPORTED = "SUPPORTED"
    FAILED = "FAILED"

    def __str__(self) -> str:
        return self.value
