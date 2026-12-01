"""
AssistantResponse Model for Part 11 — JARVIS Assistant Core Foundation.
Structured representation of assistant outputs, confirmation requests, and status reporting.
PURE DATA MODEL ONLY — NO DIRECT OS CALLS.
"""

from typing import Any, Dict, Optional
from assistant.assistant_intent import AssistantIntent


class AssistantResponse:
    """
    Structured response returned by the JARVIS Assistant layer.
    Used for feedback, status explanations, confirmation dialogs, and errors.
    """

    def __init__(
        self,
        success: bool,
        message: str,
        intent: AssistantIntent = AssistantIntent.NONE,
        action_required: bool = False,
        requires_confirmation: bool = False,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize AssistantResponse object.
        """
        self.success: bool = bool(success)
        self.message: str = message if message else ""
        self.intent: AssistantIntent = (
            intent if isinstance(intent, AssistantIntent) else AssistantIntent.NONE
        )
        self.action_required: bool = bool(action_required)
        self.requires_confirmation: bool = bool(requires_confirmation)
        self.error: Optional[str] = error
        self.metadata: Dict[str, Any] = metadata if metadata is not None else {}

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts AssistantResponse to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "message": self.message,
            "intent": str(self.intent),
            "action_required": self.action_required,
            "requires_confirmation": self.requires_confirmation,
            "error": self.error,
            "metadata": self.metadata,
        }

    def __repr__(self) -> str:
        return (
            f"AssistantResponse(success={self.success}, intent={self.intent}, "
            f"confirmation={self.requires_confirmation}, message='{self.message}')"
        )
