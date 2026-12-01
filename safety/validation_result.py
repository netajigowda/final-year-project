"""
Validation result models and validation state Enum for Part 7 — Intent Validation & Command Safety.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ValidationState(Enum):
    """
    Validation state categories for interpreted commands.
    """
    VALID = "VALID"
    INVALID_INTENT = "INVALID_INTENT"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    MISSING_PARAMETER = "MISSING_PARAMETER"
    CONFLICT = "CONFLICT"
    SAFETY_OVERRIDE = "SAFETY_OVERRIDE"
    CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"
    CONTEXT_EXPIRED = "CONTEXT_EXPIRED"
    DISABLED = "DISABLED"


@dataclass
class ValidationResult:
    """
    Structured validation decision indicating whether a command is valid and safe to execute.
    """
    is_valid: bool
    is_safe: bool
    requires_confirmation: bool
    intent: str
    query: Optional[str] = None
    confidence: float = 0.0
    reason: str = ""
    validation_state: ValidationState = ValidationState.INVALID_INTENT

    def to_dict(self) -> dict:
        """
        Return a dictionary representation of the validation result.
        """
        return {
            "is_valid": self.is_valid,
            "is_safe": self.is_safe,
            "requires_confirmation": self.requires_confirmation,
            "intent": self.intent,
            "query": self.query,
            "confidence": self.confidence,
            "reason": self.reason,
            "validation_state": self.validation_state.value,
        }
