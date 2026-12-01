"""
Context Manager Module.

Maintains recent interaction context history (ContextState) and resolves fused intents (FusionResult)
into ContextIntentResult. Performs search query preservation, context expiration,
conflict preservation, and safety override handling without executing OS actions.
"""

import time
from typing import Any, Dict, Optional

from context.context_state import ContextState
from fusion.fusion_result import FusionResult, FusionState
from utils.config_loader import load_config
from utils.logger import logger


class ContextIntentResult:
    """
    Structured output of the Context-Aware Intent Processing layer.

    Attributes:
        intent (str): Final resolved intent.
        query (Optional[str]): Preserved or extracted search query.
        confidence (float): Intent confidence score.
        used_context (bool): True if previous context was used to enrich the intent.
        reason (str): Human-readable explanation of decision rationale.
        fusion_state (Optional[str]): Source fusion state.
        safe_to_execute (bool): True if decision is clear and unambiguous.
    """

    def __init__(
        self,
        intent: str,
        query: Optional[str] = None,
        confidence: float = 0.0,
        used_context: bool = False,
        reason: str = "",
        fusion_state: Optional[str] = None,
        safe_to_execute: bool = False,
    ) -> None:
        self.intent = intent
        self.query = query
        self.confidence = confidence
        self.used_context = used_context
        self.reason = reason
        self.fusion_state = fusion_state
        self.safe_to_execute = safe_to_execute

    def to_dict(self) -> Dict[str, Any]:
        """
        Returns dictionary representation of ContextIntentResult.
        """
        return {
            "intent": self.intent,
            "query": self.query,
            "confidence": round(self.confidence, 2),
            "used_context": self.used_context,
            "reason": self.reason,
            "fusion_state": self.fusion_state,
            "safe_to_execute": self.safe_to_execute,
        }

    def __repr__(self) -> str:
        return (
            f"ContextIntentResult(intent='{self.intent}', query='{self.query}', "
            f"used_context={self.used_context}, safe_to_execute={self.safe_to_execute}, reason='{self.reason}')"
        )


class ContextManager:
    """
    Manages interaction context lifecycle, query preservation, and context-aware intent resolution.
    """

    def __init__(self, config_path: str = "config/config.json") -> None:
        """
        Initializes ContextManager with state instance and timeout settings.

        Args:
            config_path (str): Path to configuration JSON file.
        """
        self.config_path = config_path
        self.config = load_config(config_path)

        ctx_cfg = self.config.get("context", {})
        self.enabled: bool = bool(ctx_cfg.get("enabled", True))
        self.context_timeout_seconds: float = float(
            ctx_cfg.get("context_timeout_seconds", 30.0)
        )

        self._state: ContextState = ContextState()

        logger.info(
            f"ContextManager initialized | enabled={self.enabled}, "
            f"timeout={self.context_timeout_seconds}s"
        )

    def reset(self) -> None:
        """
        Resets context state to initial empty values.
        """
        self._state = ContextState()
        logger.info("ContextState reset to initial empty state.")

    def get_context(self) -> ContextState:
        """
        Returns a safe copy of the current ContextState (no direct reference exposure).
        """
        return self._state.copy()

    def update(
        self, fusion_result: FusionResult, timestamp: Optional[float] = None
    ) -> ContextIntentResult:
        """
        Updates stored context using FusionResult and produces ContextIntentResult.

        Args:
            fusion_result (FusionResult): Fused multimodal decision from Part 5.
            timestamp (Optional[float]): Custom timestamp for deterministic testing.

        Returns:
            ContextIntentResult: Context-resolved intent result.
        """
        now = timestamp if timestamp is not None else time.time()

        if not fusion_result:
            return ContextIntentResult(
                intent="UNKNOWN",
                used_context=False,
                reason="No FusionResult provided to ContextManager",
                safe_to_execute=False,
            )

        # Check context expiration
        is_expired = False
        if self._state.last_updated > 0.0:
            elapsed = now - self._state.last_updated
            if elapsed > self.context_timeout_seconds:
                is_expired = True
                logger.info(
                    f"Context expired ({elapsed:.1f}s > {self.context_timeout_seconds}s timeout)."
                )
                self._state.last_updated = 0.0
                self._state.last_query = None

        f_state = fusion_result.state
        f_intent = fusion_result.fused_intent

        # Rule 7: SAFETY_OVERRIDE — Preserve safety decision
        if f_state == FusionState.SAFETY_OVERRIDE or f_intent == "STOP_CONTROL":
            self._state.last_fused_intent = "STOP_CONTROL"
            self._state.last_gesture_intent = fusion_result.gesture_intent
            self._state.last_voice_intent = fusion_result.voice_intent
            self._state.last_confidence = 1.0
            self._state.last_fusion_state = f_state.value
            self._state.interaction_count += 1
            self._state.last_updated = now

            return ContextIntentResult(
                intent="STOP_CONTROL",
                query=None,
                confidence=1.0,
                used_context=False,
                reason="Safety override: STOP_CONTROL preserved",
                fusion_state=f_state.value,
                safe_to_execute=True,
            )

        # Rule 6: CONFLICT — Do not resolve conflict by guessing
        if f_state == FusionState.CONFLICT:
            self._state.last_fused_intent = "UNKNOWN"
            self._state.last_gesture_intent = fusion_result.gesture_intent
            self._state.last_voice_intent = fusion_result.voice_intent
            self._state.last_confidence = 0.0
            self._state.last_fusion_state = f_state.value
            self._state.interaction_count += 1
            self._state.last_updated = now

            return ContextIntentResult(
                intent="UNKNOWN",
                query=None,
                confidence=0.0,
                used_context=False,
                reason="Multimodal conflict: intent left unresolved",
                fusion_state=f_state.value,
                safe_to_execute=False,
            )

        # Rule 5: NO_INPUT — Do not create a fake action
        if f_state == FusionState.NO_INPUT:
            return ContextIntentResult(
                intent="UNKNOWN",
                query=None,
                confidence=0.0,
                used_context=False,
                reason="No new input provided",
                fusion_state=f_state.value,
                safe_to_execute=False,
            )

        # Rule 4: SEARCH Query Handling & Context Preservation
        used_context = False
        final_query = None

        if f_intent == "SEARCH":
            if fusion_result.query and fusion_result.query.strip():
                final_query = fusion_result.query.strip()
                used_context = False
                reason_str = f"Search intent with query '{final_query}'"
            elif not is_expired and self._state.last_query:
                final_query = self._state.last_query
                used_context = True
                reason_str = f"Preserved previous search query '{final_query}' from context"
            else:
                final_query = None
                used_context = False
                reason_str = "Search intent without query"
        else:
            final_query = fusion_result.query
            used_context = False
            reason_str = f"Resolved intent '{f_intent}' from fusion decision"

        # Update ContextState
        self._state.last_fused_intent = f_intent
        self._state.last_gesture_intent = fusion_result.gesture_intent
        self._state.last_voice_intent = fusion_result.voice_intent
        if final_query is not None:
            self._state.last_query = final_query
        self._state.last_confidence = fusion_result.confidence
        self._state.last_fusion_state = f_state.value
        self._state.interaction_count += 1
        self._state.last_updated = now

        return ContextIntentResult(
            intent=f_intent,
            query=final_query,
            confidence=fusion_result.confidence,
            used_context=used_context,
            reason=reason_str,
            fusion_state=f_state.value,
            safe_to_execute=fusion_result.safe_to_execute,
        )
