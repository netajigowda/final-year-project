"""
ConversationMemory Engine for Part 14 — Context + Conversation Memory.
Maintains a bounded history of structured, privacy-sanitized assistant interaction turns.
PURE SEMANTIC MEMORY ONLY — NO OS EXECUTIONS, AUDIO STORAGE, OR SENSITIVE CREDENTIALS.
"""

import re
import time
from typing import Any, Dict, List, Optional
from assistant.assistant_intent import AssistantIntent, RiskLevel
from assistant.assistant_request import AssistantRequest
from utils.logger import logger


class ConversationTurn:
    """
    Structured representation of a single conversation turn in ConversationMemory.
    """

    def __init__(
        self,
        turn_id: int,
        timestamp: float,
        original_text: str,
        normalized_text: str,
        intent: AssistantIntent,
        target: Optional[str],
        parameters: Dict[str, Any],
        confidence: float,
        risk_level: RiskLevel,
        success: bool,
    ) -> None:
        self.turn_id = turn_id
        self.timestamp = timestamp
        self.original_text = original_text
        self.normalized_text = normalized_text
        self.intent = intent if isinstance(intent, AssistantIntent) else AssistantIntent.UNKNOWN
        self.target = target
        self.parameters = parameters if parameters is not None else {}
        self.confidence = confidence
        self.risk_level = risk_level if isinstance(risk_level, RiskLevel) else RiskLevel.SAFE
        self.success = bool(success)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts turn to JSON-serializable dictionary.
        """
        return {
            "turn_id": self.turn_id,
            "timestamp": self.timestamp,
            "original_text": self.original_text,
            "normalized_text": self.normalized_text,
            "intent": str(self.intent),
            "target": self.target,
            "parameters": self.parameters,
            "confidence": round(self.confidence, 2),
            "risk_level": str(self.risk_level),
            "success": self.success,
        }

    def __repr__(self) -> str:
        return (
            f"ConversationTurn(id={self.turn_id}, intent={self.intent}, target='{self.target}', "
            f"confidence={self.confidence:.2f}, success={self.success})"
        )


class ConversationMemory:
    """
    Bounded conversation memory holding structured interaction turns for JARVIS Assistant.
    """

    # Privacy filter regex for sensitive credentials / passwords / tokens
    SENSITIVE_PATTERNS = [
        r"(?i)(password|passwd|pwd)\s*[:=]\s*\S+",
        r"(?i)(token|bearer|api[_-]?key|secret)\s*[:=]\s*\S+",
    ]

    def __init__(self, max_history: int = 20) -> None:
        """
        Initialize ConversationMemory.

        Args:
            max_history (int): Maximum number of turns retained in memory history.
        """
        self.max_history: int = max(1, int(max_history))
        self._history: List[ConversationTurn] = []
        self._turn_counter: int = 0
        logger.info(f"ConversationMemory initialized | max_history={self.max_history}")

    @classmethod
    def sanitize_text(cls, text: str) -> str:
        """
        Sanitizes text by masking sensitive credentials, tokens, or passwords.
        """
        if not text:
            return ""

        clean = text
        for pattern in cls.SENSITIVE_PATTERNS:
            clean = re.sub(pattern, r"\1=[REDACTED]", clean)
        return clean

    def add_turn(self, request: AssistantRequest, success: bool = True) -> ConversationTurn:
        """
        Adds an AssistantRequest turn to conversation memory history.

        Args:
            request (AssistantRequest): Enriched or raw AssistantRequest.
            success (bool): Outcome success flag.

        Returns:
            ConversationTurn: Added turn object.
        """
        self._turn_counter += 1
        turn = ConversationTurn(
            turn_id=self._turn_counter,
            timestamp=request.timestamp or time.time(),
            original_text=self.sanitize_text(request.original_text),
            normalized_text=self.sanitize_text(request.normalized_text),
            intent=request.intent,
            target=request.target,
            parameters=request.parameters,
            confidence=request.confidence,
            risk_level=request.risk_level,
            success=success,
        )

        self._history.append(turn)

        # Enforce bounded history limit
        while len(self._history) > self.max_history:
            evicted = self._history.pop(0)
            logger.debug(f"ConversationMemory evicted oldest turn_id={evicted.turn_id}")

        return turn

    def get_history(self, limit: Optional[int] = None) -> List[ConversationTurn]:
        """
        Returns history entries up to limit.
        """
        if limit is not None and limit > 0:
            return list(self._history[-limit:])
        return list(self._history)

    def get_last_turn(self) -> Optional[ConversationTurn]:
        """
        Returns the most recent conversation turn, if available.
        """
        if self._history:
            return self._history[-1]
        return None

    def get_last_turn_with_intent(self, intent: AssistantIntent) -> Optional[ConversationTurn]:
        """
        Returns the most recent turn matching a given AssistantIntent.
        """
        for turn in reversed(self._history):
            if turn.intent == intent:
                return turn
        return None

    def clear_history(self) -> None:
        """
        Clears all conversation memory history.
        """
        self._history.clear()
        logger.info("ConversationMemory history cleared.")

    def size(self) -> int:
        """
        Returns current history count.
        """
        return len(self._history)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts memory summary to dictionary format.
        """
        return {
            "max_history": self.max_history,
            "current_size": self.size(),
            "turn_counter": self._turn_counter,
            "history": [turn.to_dict() for turn in self._history],
        }
