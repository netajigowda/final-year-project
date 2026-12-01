"""
Context State Model.

Encapsulates stored interaction context history (intents, queries, confidence, timestamps, counts).
"""

import copy
import time
from typing import Any, Dict, Optional


class ContextState:
    """
    Data model representing stored interaction context.
    """

    def __init__(
        self,
        last_fused_intent: Optional[str] = None,
        last_gesture_intent: Optional[str] = None,
        last_voice_intent: Optional[str] = None,
        last_query: Optional[str] = None,
        last_confidence: float = 0.0,
        last_fusion_state: Optional[str] = None,
        interaction_count: int = 0,
        last_updated: float = 0.0,
    ) -> None:
        self.last_fused_intent = last_fused_intent
        self.last_gesture_intent = last_gesture_intent
        self.last_voice_intent = last_voice_intent
        self.last_query = last_query
        self.last_confidence = last_confidence
        self.last_fusion_state = last_fusion_state
        self.interaction_count = interaction_count
        self.last_updated = last_updated

    def copy(self) -> "ContextState":
        """
        Returns a deep copy of ContextState to prevent exposing internal mutable state.
        """
        return copy.deepcopy(self)

    def to_dict(self) -> Dict[str, Any]:
        """
        Returns dictionary representation of ContextState.
        """
        return {
            "last_fused_intent": self.last_fused_intent,
            "last_gesture_intent": self.last_gesture_intent,
            "last_voice_intent": self.last_voice_intent,
            "last_query": self.last_query,
            "last_confidence": round(self.last_confidence, 2),
            "last_fusion_state": self.last_fusion_state,
            "interaction_count": self.interaction_count,
            "last_updated": self.last_updated,
        }

    def __repr__(self) -> str:
        return (
            f"ContextState(intent='{self.last_fused_intent}', query='{self.last_query}', "
            f"count={self.interaction_count}, state='{self.last_fusion_state}')"
        )
