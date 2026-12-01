"""
Voice Command Model and Text Parser.

Defines structured voice command representations (VoiceCommandType, VoiceCommand)
and safe text parsing/normalization logic.
"""

import re
from enum import Enum
from typing import Any, Dict, Optional


class VoiceCommandType(str, Enum):
    """
    Supported voice command categories.
    """

    NONE = "NONE"
    MOVE_CURSOR = "MOVE_CURSOR"
    LEFT_CLICK = "LEFT_CLICK"
    RIGHT_CLICK = "RIGHT_CLICK"
    DOUBLE_CLICK = "DOUBLE_CLICK"
    SCROLL_UP = "SCROLL_UP"
    SCROLL_DOWN = "SCROLL_DOWN"
    COPY = "COPY"
    PASTE = "PASTE"
    SEARCH = "SEARCH"
    STOP_CONTROL = "STOP_CONTROL"
    UNKNOWN = "UNKNOWN"


class VoiceCommand:
    """
    Structured representation of a recognized voice command.
    Contains intent, raw speech, normalized text, search query, confidence, and status.
    """

    def __init__(
        self,
        command_type: VoiceCommandType,
        raw_text: str = "",
        normalized_text: str = "",
        query: Optional[str] = None,
        confidence: float = 1.0,
        is_recognized: bool = True,
        error_message: Optional[str] = None,
    ) -> None:
        self.command_type = command_type
        self.raw_text = raw_text
        self.normalized_text = normalized_text
        self.query = query
        self.confidence = confidence
        self.is_recognized = is_recognized
        self.error_message = error_message

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts VoiceCommand object to dictionary format.
        """
        return {
            "command": self.command_type.value,
            "raw_text": self.raw_text,
            "normalized_text": self.normalized_text,
            "query": self.query,
            "confidence": round(self.confidence, 2),
            "is_recognized": self.is_recognized,
            "error_message": self.error_message,
        }

    def __repr__(self) -> str:
        return f"VoiceCommand(type={self.command_type.value}, text='{self.normalized_text}', query={self.query})"


def normalize_speech_text(text: str) -> str:
    """
    Normalizes speech text:
    - Lowercase
    - Strip punctuation
    - Collapse extra whitespace
    """
    if not text:
        return ""
    # Convert to lowercase
    normalized = text.lower()
    # Strip punctuation (keep alphanumeric characters and spaces)
    normalized = re.sub(r"[^\w\s]", "", normalized)
    # Collapse multiple spaces
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def parse_command_text(
    raw_text: str, confidence: float = 1.0, wake_word: str = "hey control"
) -> VoiceCommand:
    """
    Parses normalized speech text into a structured VoiceCommand.
    Uses explicit deterministic rule matching to prevent arbitrary speech execution.

    Args:
        raw_text (str): Raw transcript from speech recognition.
        confidence (float): Recognition confidence score.
        wake_word (str): Optional wake word phrase to normalize and strip.

    Returns:
        VoiceCommand: Structured command object.
    """
    if not raw_text or not raw_text.strip():
        return VoiceCommand(
            command_type=VoiceCommandType.UNKNOWN,
            raw_text=raw_text,
            normalized_text="",
            confidence=0.0,
            is_recognized=False,
            error_message="Empty speech input",
        )

    norm_text = normalize_speech_text(raw_text)

    if not norm_text:
        return VoiceCommand(
            command_type=VoiceCommandType.UNKNOWN,
            raw_text=raw_text,
            normalized_text="",
            confidence=0.0,
            is_recognized=False,
            error_message="Text normalization resulted in empty string",
        )

    clean_wake = normalize_speech_text(wake_word) if wake_word else "hey control"

    # Known harmless prefixes (wake words, polite prefixes)
    known_prefixes = [clean_wake, "hey control", "control", "please", "hey"]
    # Filter out empty prefixes and deduplicate while preserving order
    seen_prefixes = set()
    ordered_prefixes = []
    for p in known_prefixes:
        if p and p not in seen_prefixes:
            seen_prefixes.add(p)
            ordered_prefixes.append(p)
    # Sort prefixes by descending length so longer prefixes match first
    ordered_prefixes.sort(key=len, reverse=True)

    # Known harmless suffixes (fillers like "the cursor")
    known_suffixes = ["the cursor", "the curs", "cursor", "please"]
    known_suffixes.sort(key=len, reverse=True)

    # 1. Handle wake-word / noise-only input (e.g. "hey control" or "control")
    if norm_text in ordered_prefixes:
        return VoiceCommand(
            command_type=VoiceCommandType.NONE,
            raw_text=raw_text,
            normalized_text=norm_text,
            confidence=confidence,
            is_recognized=True,
            error_message=None,
        )

    target_text = norm_text

    # 2. Strip prefix if present
    for prefix in ordered_prefixes:
        if target_text.startswith(prefix + " "):
            target_text = target_text[len(prefix) + 1:].strip()
            break

    # 3. Strip suffix if present
    for suffix in known_suffixes:
        if target_text.endswith(" " + suffix):
            target_text = target_text[:-len(suffix) - 1].strip()
            break

    # 4. Strict Command Rule Mappings
    if target_text in ("left click", "click", "click left"):
        return VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text, target_text, confidence=confidence)

    if target_text in ("right click", "click right"):
        return VoiceCommand(VoiceCommandType.RIGHT_CLICK, raw_text, target_text, confidence=confidence)

    if target_text in ("double click",):
        return VoiceCommand(VoiceCommandType.DOUBLE_CLICK, raw_text, target_text, confidence=confidence)

    if target_text in ("scroll up", "scrolling up", "up"):
        return VoiceCommand(VoiceCommandType.SCROLL_UP, raw_text, target_text, confidence=confidence)

    if target_text in ("scroll down", "scrolling down", "down"):
        return VoiceCommand(VoiceCommandType.SCROLL_DOWN, raw_text, target_text, confidence=confidence)

    if target_text in ("copy",):
        return VoiceCommand(VoiceCommandType.COPY, raw_text, target_text, confidence=confidence)

    if target_text in ("paste",):
        return VoiceCommand(VoiceCommandType.PASTE, raw_text, target_text, confidence=confidence)

    if target_text in ("stop control", "emergency stop", "stop"):
        return VoiceCommand(VoiceCommandType.STOP_CONTROL, raw_text, target_text, confidence=confidence)

    if target_text in ("move cursor", "move"):
        return VoiceCommand(VoiceCommandType.MOVE_CURSOR, raw_text, target_text, confidence=confidence)

    # Controlled Search Command Parsing ("search for <query>" or "search <query>")
    if target_text.startswith("search for "):
        query_str = target_text[len("search for "):].strip()
        if query_str:
            return VoiceCommand(
                VoiceCommandType.SEARCH,
                raw_text,
                target_text,
                query=query_str,
                confidence=confidence,
            )

    if target_text.startswith("search ") and not target_text == "search":
        query_str = target_text[len("search "):].strip()
        if query_str:
            return VoiceCommand(
                VoiceCommandType.SEARCH,
                raw_text,
                target_text,
                query=query_str,
                confidence=confidence,
            )

    # Unmapped / Unrecognized phrases map safely to UNKNOWN
    return VoiceCommand(
        command_type=VoiceCommandType.UNKNOWN,
        raw_text=raw_text,
        normalized_text=norm_text,
        confidence=0.0,
        is_recognized=False,
        error_message=f"Unrecognized voice command phrase: '{norm_text}'",
    )
