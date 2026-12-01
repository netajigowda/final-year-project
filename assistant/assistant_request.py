"""
AssistantRequest Data Structure for Part 11 — JARVIS Assistant Core Foundation.
Common Internal Representation for structured natural-language assistant intent resolution.
PURE DATA MODEL ONLY — NO OS EXECUTIONS OR IMPORTS OF PYAUTOGUI/SUBPROCESS.
"""

import time
from typing import Any, Dict, List, Optional
from assistant.assistant_intent import AssistantIntent, RiskLevel, get_default_risk_level


class AssistantRequest:
    """
    Structured Assistant Request Data Model.
    Serves as the common internal representation across all supported natural languages
    and feeds into the Context, Task Planner, and Safety Manager modules in future parts.
    """

    def __init__(
        self,
        intent: AssistantIntent,
        original_text: str,
        normalized_text: str,
        language: str = "en",
        confidence: float = 1.0,
        target: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
        requires_confirmation: Optional[bool] = None,
        risk_level: Optional[RiskLevel] = None,
        is_safe: Optional[bool] = None,
        context_reference: Optional[str] = None,
        is_multi_step: bool = False,
        steps_preview: Optional[List[Dict[str, Any]]] = None,
        requires_clarification: bool = False,
        resolved_reference: Optional[str] = None,
        timestamp: Optional[float] = None,
    ) -> None:
        """
        Initialize AssistantRequest object.
        """
        self.intent: AssistantIntent = intent if isinstance(intent, AssistantIntent) else AssistantIntent.UNKNOWN
        self.original_text: str = original_text if original_text is not None else ""
        self.normalized_text: str = normalized_text if normalized_text is not None else ""
        self.language: str = language if language else "en"
        self.confidence: float = max(0.0, min(1.0, float(confidence)))
        self.target: Optional[str] = target
        self.parameters: Dict[str, Any] = parameters if parameters is not None else {}
        self.context_reference: Optional[str] = context_reference
        self.is_multi_step: bool = bool(is_multi_step)
        self.steps_preview: List[Dict[str, Any]] = steps_preview if steps_preview is not None else []
        self.requires_clarification: bool = bool(requires_clarification)
        self.resolved_reference: Optional[str] = resolved_reference
        self.timestamp: float = timestamp if timestamp is not None else time.time()

        # Deduce RiskLevel if not explicitly supplied
        if risk_level is not None:
            self.risk_level: RiskLevel = risk_level
        else:
            self.risk_level = get_default_risk_level(self.intent)

        # Deduce confirmation requirement based on risk level if not explicitly provided
        if requires_confirmation is not None:
            self.requires_confirmation: bool = bool(requires_confirmation)
        else:
            self.requires_confirmation = self.risk_level in (
                RiskLevel.CONFIRMATION_REQUIRED,
                RiskLevel.HIGH_RISK,
            )

        # Deduce safety classification (HIGH_RISK or UNKNOWN with 0 conf marked as unsafe for auto-exec)
        if is_safe is not None:
            self.is_safe: bool = bool(is_safe)
        else:
            self.is_safe = self.risk_level != RiskLevel.HIGH_RISK and self.intent != AssistantIntent.UNKNOWN

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts AssistantRequest object into a clean JSON-serializable dictionary.
        """
        return {
            "intent": str(self.intent),
            "original_text": self.original_text,
            "normalized_text": self.normalized_text,
            "language": self.language,
            "confidence": round(self.confidence, 2),
            "target": self.target,
            "parameters": self.parameters,
            "requires_confirmation": self.requires_confirmation,
            "risk_level": str(self.risk_level),
            "is_safe": self.is_safe,
            "context_reference": self.context_reference,
            "is_multi_step": self.is_multi_step,
            "steps_preview": self.steps_preview,
            "requires_clarification": self.requires_clarification,
            "resolved_reference": self.resolved_reference,
            "timestamp": self.timestamp,
        }

    def __repr__(self) -> str:
        return (
            f"AssistantRequest(intent={self.intent}, target='{self.target}', "
            f"params={self.parameters}, risk={self.risk_level}, "
            f"confirmation={self.requires_confirmation}, confidence={self.confidence:.2f})"
        )
