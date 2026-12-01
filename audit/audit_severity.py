"""
AuditSeverity Enum Definition for Part 24 — Security Audit Logging & Event Monitoring.
Defines standardized security severity classification levels.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum


class AuditSeverity(Enum):
    """
    Severity levels for security audit events.
    """
    INFO = "INFO"
    WARNING = "WARNING"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

    def __str__(self) -> str:
        return self.value

    @property
    def level_weight(self) -> int:
        weights = {
            "INFO": 1,
            "WARNING": 2,
            "HIGH": 3,
            "CRITICAL": 4,
        }
        return weights.get(self.value, 1)
