"""
ConfirmationResult model for Part 18 — User Confirmation Manager.
Encapsulates structured verification decision outputs returned by ConfirmationManager.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from confirmation.confirmation_state import ConfirmationState


@dataclass
class ConfirmationResult:
    """
    Structured decision result output returned by ConfirmationManager.

    Attributes:
        success (bool): True if request was successfully created or approved.
        state (str): ConfirmationState string.
        confirmation_id (Optional[str]): Confirmation request ID.
        plan_id (Optional[str]): TaskPlan ID.
        plan_fingerprint (Optional[str]): SHA-256 fingerprint.
        user_id (Optional[str]): User ID associated with request.
        requires_confirmation (bool): True if plan required explicit approval.
        summary (str): Human-readable confirmation description.
        reason (str): Detailed decision explanation.
        timestamp (float): Timestamp of decision.
        metadata (Dict[str, Any]): Contextual metadata.
    """
    success: bool = False
    state: str = ConfirmationState.NONE.value
    confirmation_id: Optional[str] = None
    plan_id: Optional[str] = None
    plan_fingerprint: Optional[str] = None
    user_id: Optional[str] = None
    requires_confirmation: bool = False
    summary: str = ""
    reason: str = ""
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts ConfirmationResult to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "state": str(self.state),
            "confirmation_id": self.confirmation_id,
            "plan_id": self.plan_id,
            "plan_fingerprint": self.plan_fingerprint,
            "user_id": self.user_id,
            "requires_confirmation": self.requires_confirmation,
            "summary": self.summary,
            "reason": self.reason,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }
