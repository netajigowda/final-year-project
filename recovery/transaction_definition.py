"""
Transaction Definition Models for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Defines explicit TransactionState, RecoveryState, and ActionReversibility classifications.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum


class TransactionState(Enum):
    """
    Explicit status classifications for task transaction lifecycle.
    """
    NOT_REQUIRED = "NOT_REQUIRED"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    RECOVERING = "RECOVERING"
    ROLLED_BACK = "ROLLED_BACK"
    PARTIALLY_ROLLED_BACK = "PARTIALLY_ROLLED_BACK"
    RECOVERED = "RECOVERED"
    UNRECOVERABLE = "UNRECOVERABLE"
    CANCELLED = "CANCELLED"

    def __str__(self) -> str:
        return self.value


class RecoveryState(Enum):
    """
    Explicit status classifications for task recovery and rollback workflow.
    """
    NOT_REQUIRED = "NOT_REQUIRED"
    PENDING = "PENDING"
    CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"
    IN_PROGRESS = "IN_PROGRESS"
    RECOVERED = "RECOVERED"
    ROLLED_BACK = "ROLLED_BACK"
    PARTIALLY_ROLLED_BACK = "PARTIALLY_ROLLED_BACK"
    UNRECOVERABLE = "UNRECOVERABLE"
    CANCELLED = "CANCELLED"

    def __str__(self) -> str:
        return self.value


class ActionReversibility(Enum):
    """
    Classification of action reversibility for rollback safety analysis.
    """
    REVERSIBLE = "REVERSIBLE"
    PARTIALLY_REVERSIBLE = "PARTIALLY_REVERSIBLE"
    IRREVERSIBLE = "IRREVERSIBLE"
    NON_RECOVERABLE = "NON_RECOVERABLE"

    def __str__(self) -> str:
        return self.value
