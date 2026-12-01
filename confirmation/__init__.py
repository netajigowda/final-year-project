"""
Confirmation package initializer for Part 18 — User Confirmation Manager.
"""

from confirmation.confirmation_state import ConfirmationState
from confirmation.confirmation_request import ConfirmationRequest, calculate_plan_fingerprint
from confirmation.confirmation_result import ConfirmationResult
from confirmation.confirmation_parser import ConfirmationParser, ConfirmationResponseType, parse_confirmation_response
from confirmation.confirmation_manager import ConfirmationManager

__all__ = [
    "ConfirmationState",
    "ConfirmationRequest",
    "calculate_plan_fingerprint",
    "ConfirmationResult",
    "ConfirmationParser",
    "ConfirmationResponseType",
    "parse_confirmation_response",
    "ConfirmationManager",
]
