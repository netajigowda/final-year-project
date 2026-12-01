"""
Intent validator implementation for Part 7 — Intent Validation & Command Safety.
Validates ContextIntentResult against safety policies, confidence thresholds,
intent allow-lists, parameter requirements, and safety overrides without executing OS actions.
"""

from typing import Any, Dict, Optional, Set, Union
from context.context_manager import ContextIntentResult
from utils.config_loader import load_config
from utils.logger import logger
from safety.validation_result import ValidationResult, ValidationState


RECOGNIZED_INTENTS: Set[str] = {
    "NONE",
    "MOVE_CURSOR",
    "LEFT_CLICK",
    "RIGHT_CLICK",
    "DOUBLE_CLICK",
    "SCROLL_UP",
    "SCROLL_DOWN",
    "COPY",
    "PASTE",
    "SEARCH",
    "STOP_CONTROL",
    "UNKNOWN",
}


class IntentValidator:
    """
    Validates interpreted multimodal context intents against safety policies,
    confidence thresholds, required parameters, and conflict states.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """
        Initialize the IntentValidator with safety configurations.
        """
        if config is None:
            full_config = load_config()
            config = full_config.get("safety", {})


        self.enabled: bool = bool(config.get("enabled", True))
        self.minimum_confidence: float = float(config.get("minimum_confidence", 0.70))
        self.require_confirmation_for_sensitive_actions: bool = bool(
            config.get("require_confirmation_for_sensitive_actions", True)
        )

        logger.info(
            f"IntentValidator initialized | enabled={self.enabled}, "
            f"min_confidence={self.minimum_confidence:.2f}, "
            f"require_confirmation={self.require_confirmation_for_sensitive_actions}"
        )

    def validate(self, context_result: Any) -> ValidationResult:
        """
        Validate a ContextIntentResult or compatible input object.

        Returns a ValidationResult indicating validity, safety, confirmation requirement,
        and state description. Does NOT execute OS actions.
        """
        # 1. Defensive input handling for None or malformed objects
        if context_result is None:
            return ValidationResult(
                is_valid=False,
                is_safe=False,
                requires_confirmation=False,
                intent="UNKNOWN",
                query=None,
                confidence=0.0,
                reason="Input context result is None.",
                validation_state=ValidationState.INVALID_INTENT,
            )

        # Extract attributes safely from dataclass, object, or dict
        if isinstance(context_result, dict):
            intent_raw = context_result.get("intent")
            query_raw = context_result.get("query")
            confidence_raw = context_result.get("confidence", 0.0)
            reason_raw = str(context_result.get("reason", ""))
        else:
            intent_raw = getattr(context_result, "intent", None)
            query_raw = getattr(context_result, "query", None)
            confidence_raw = getattr(context_result, "confidence", 0.0)
            reason_raw = str(getattr(context_result, "reason", ""))

        # Validate raw intent type
        if not isinstance(intent_raw, str):
            intent = "UNKNOWN"
        else:
            intent = intent_raw.strip().upper()

        # Validate raw query type
        if query_raw is not None and not isinstance(query_raw, str):
            query = None
        else:
            query = query_raw

        # Validate confidence score type
        try:
            confidence = float(confidence_raw)
        except (ValueError, TypeError):
            confidence = 0.0

        # Clamp confidence to [0.0, 1.0] range safely
        if confidence < 0.0 or confidence > 1.0:
            confidence = max(0.0, min(1.0, confidence))

        # 2. Safety disabled mode check (fails safely)
        if not self.enabled:
            return ValidationResult(
                is_valid=False,
                is_safe=False,
                requires_confirmation=False,
                intent=intent,
                query=query,
                confidence=confidence,
                reason="Safety module is disabled in configuration.",
                validation_state=ValidationState.DISABLED,
            )

        # 3. Emergency Safety Override (STOP_CONTROL)
        if intent == "STOP_CONTROL":
            return ValidationResult(
                is_valid=True,
                is_safe=True,
                requires_confirmation=False,
                intent="STOP_CONTROL",
                query=None,
                confidence=confidence,
                reason="Emergency safety override active (STOP_CONTROL).",
                validation_state=ValidationState.SAFETY_OVERRIDE,
            )

        # 4. Unresolved Multimodal Conflict Check
        if "conflict" in reason_raw.lower() or intent == "UNKNOWN" and "conflict" in reason_raw.lower():
            return ValidationResult(
                is_valid=False,
                is_safe=False,
                requires_confirmation=False,
                intent="UNKNOWN",
                query=None,
                confidence=confidence,
                reason="Command rejected due to unresolved multimodal conflict.",
                validation_state=ValidationState.CONFLICT,
            )

        # 5. Check NONE intent
        if intent == "NONE":
            return ValidationResult(
                is_valid=False,
                is_safe=False,
                requires_confirmation=False,
                intent="NONE",
                query=None,
                confidence=confidence,
                reason="No command specified (NONE).",
                validation_state=ValidationState.INVALID_INTENT,
            )

        # 6. Check UNKNOWN or unrecognized intent
        if intent == "UNKNOWN" or intent not in RECOGNIZED_INTENTS:
            return ValidationResult(
                is_valid=False,
                is_safe=False,
                requires_confirmation=False,
                intent=intent,
                query=None,
                confidence=confidence,
                reason=f"Unknown or unsupported intent '{intent}'.",
                validation_state=ValidationState.INVALID_INTENT,
            )

        # 7. Confidence validation
        if confidence < self.minimum_confidence:
            return ValidationResult(
                is_valid=False,
                is_safe=False,
                requires_confirmation=False,
                intent=intent,
                query=query,
                confidence=confidence,
                reason=f"Confidence {confidence:.2f} is below minimum required threshold {self.minimum_confidence:.2f}.",
                validation_state=ValidationState.LOW_CONFIDENCE,
            )

        # 8. SEARCH parameter validation & context expiration check
        if intent == "SEARCH":
            if not query or len(query.strip()) == 0:
                if "expired" in reason_raw.lower():
                    return ValidationResult(
                        is_valid=False,
                        is_safe=False,
                        requires_confirmation=False,
                        intent="SEARCH",
                        query=None,
                        confidence=confidence,
                        reason="Required context expired for SEARCH command.",
                        validation_state=ValidationState.CONTEXT_EXPIRED,
                    )
                return ValidationResult(
                    is_valid=False,
                    is_safe=False,
                    requires_confirmation=False,
                    intent="SEARCH",
                    query=None,
                    confidence=confidence,
                    reason="SEARCH intent requires a valid non-empty query string.",
                    validation_state=ValidationState.MISSING_PARAMETER,
                )
            return ValidationResult(
                is_valid=True,
                is_safe=True,
                requires_confirmation=False,
                intent="SEARCH",
                query=query,
                confidence=confidence,
                reason=f"Valid SEARCH intent with query '{query}'.",
                validation_state=ValidationState.VALID,
            )

        # 9. Valid normal intents (LEFT_CLICK, RIGHT_CLICK, DOUBLE_CLICK, SCROLL_UP, SCROLL_DOWN, COPY, PASTE, MOVE_CURSOR)
        return ValidationResult(
            is_valid=True,
            is_safe=True,
            requires_confirmation=False,
            intent=intent,
            query=query,
            confidence=confidence,
            reason=f"Intent '{intent}' validated successfully.",
            validation_state=ValidationState.VALID,
        )
