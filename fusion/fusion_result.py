"""
Multimodal Fusion Result Data Model.

Defines structured representations for fused multimodal decision outputs (FusionState, FusionResult).
"""

from enum import Enum
from typing import Any, Dict, Optional


class FusionState(str, Enum):
    """
    Multimodal fusion state categories.
    """

    NO_INPUT = "NO_INPUT"
    GESTURE_ONLY = "GESTURE_ONLY"
    VOICE_ONLY = "VOICE_ONLY"
    AGREEMENT = "AGREEMENT"
    CONFLICT = "CONFLICT"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    SAFETY_OVERRIDE = "SAFETY_OVERRIDE"
    UNKNOWN = "UNKNOWN"


class FusionResult:
    """
    Structured result model representing the decision of the Multimodal Fusion layer.

    Attributes:
        fused_intent (str): The consolidated target intent (e.g. "LEFT_CLICK", "SEARCH", "STOP_CONTROL").
        state (FusionState): State classification (AGREEMENT, CONFLICT, GESTURE_ONLY, etc.).
        confidence (float): Documented derived confidence score.
        gesture_intent (Optional[str]): Source gesture intent if present.
        voice_intent (Optional[str]): Source voice intent if present.
        query (Optional[str]): Extracted query string (for SEARCH intent).
        is_conflict (bool): True if contradictory inputs were detected.
        safe_to_execute (bool): True if multimodal decision is clear and unambiguous.
        reason (str): Human-readable explanation of fusion decision rationale.
    """

    def __init__(
        self,
        fused_intent: str,
        state: FusionState,
        confidence: float = 0.0,
        gesture_intent: Optional[str] = None,
        voice_intent: Optional[str] = None,
        query: Optional[str] = None,
        is_conflict: bool = False,
        safe_to_execute: bool = False,
        reason: str = "",
    ) -> None:
        self.fused_intent = fused_intent
        self.state = state
        self.confidence = confidence
        self.gesture_intent = gesture_intent
        self.voice_intent = voice_intent
        self.query = query
        self.is_conflict = is_conflict
        self.safe_to_execute = safe_to_execute
        self.reason = reason

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts FusionResult object to dictionary representation.
        """
        return {
            "fused_intent": self.fused_intent,
            "state": self.state.value,
            "confidence": round(self.confidence, 2),
            "gesture_intent": self.gesture_intent,
            "voice_intent": self.voice_intent,
            "query": self.query,
            "is_conflict": self.is_conflict,
            "safe_to_execute": self.safe_to_execute,
            "reason": self.reason,
        }

    def __repr__(self) -> str:
        return (
            f"FusionResult(fused_intent='{self.fused_intent}', state={self.state.value}, "
            f"confidence={self.confidence:.2f}, safe_to_execute={self.safe_to_execute}, reason='{self.reason}')"
        )
