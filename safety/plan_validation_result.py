"""
PlanValidationResult model for Part 16 — JARVIS Plan Validation + Safety Gate.
Encapsulates structured validation decision, risk classification, confirmation requirements,
and execution readiness for TaskPlans.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class PlanValidationStatus(Enum):
    """
    Validation status enum for TaskPlan evaluation.
    """
    VALID = "VALID"
    CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"
    BLOCKED = "BLOCKED"
    INVALID = "INVALID"
    EMPTY_PLAN = "EMPTY_PLAN"
    DEPENDENCY_ERROR = "DEPENDENCY_ERROR"
    MISSING_PARAMETER = "MISSING_PARAMETER"
    UNKNOWN_INTENT = "UNKNOWN_INTENT"
    HIGH_RISK = "HIGH_RISK"
    SAFETY_OVERRIDE = "SAFETY_OVERRIDE"

    def __str__(self) -> str:
        return self.value


@dataclass
class PlanValidationResult:
    """
    Structured validation decision returned by PlanSafetyGate.

    Attributes:
        is_valid (bool): True if plan is structurally valid.
        is_safe (bool): True if plan passes structural safety rules.
        can_execute (bool): True ONLY if plan can proceed directly to execution layer.
        requires_confirmation (bool): True if plan requires user confirmation before execution.
        status (str): Plan validation status string.
        risk_level (str): Overall aggregated risk level ('SAFE', 'LOW_RISK', 'CONFIRMATION_REQUIRED', 'HIGH_RISK').
        message (str): Human-readable summary of validation outcome.
        blocked_reason (Optional[str]): Detailed reason if plan is blocked or invalid.
        invalid_steps (List[str]): List of step_ids associated with validation errors.
        warnings (List[str]): Non-blocking informational warning messages.
        metadata (Dict[str, Any]): Additional context or metadata.
    """
    is_valid: bool = False
    is_safe: bool = False
    can_execute: bool = False
    requires_confirmation: bool = False
    status: str = PlanValidationStatus.INVALID.value
    risk_level: str = "SAFE"
    message: str = ""
    blocked_reason: Optional[str] = None
    invalid_steps: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts PlanValidationResult to a JSON-serializable dictionary.
        """
        return {
            "is_valid": self.is_valid,
            "is_safe": self.is_safe,
            "can_execute": self.can_execute,
            "requires_confirmation": self.requires_confirmation,
            "status": str(self.status),
            "risk_level": str(self.risk_level),
            "message": self.message,
            "blocked_reason": self.blocked_reason,
            "invalid_steps": list(self.invalid_steps),
            "warnings": list(self.warnings),
            "metadata": dict(self.metadata),
        }
