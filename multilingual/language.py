"""
Language Enum Definition for Part 12 — Multilingual JARVIS Voice Engine.
Defines supported languages and SpeechRecognition locale conversions.
PURE DATA MODEL ONLY — NO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum
from typing import Dict, Optional


class Language(Enum):
    """
    Supported Language Enum for Multilingual JARVIS Engine.
    Represents ISO 639-1 language codes for English, Telugu, Hindi, Kannada, Tamil, and Unknown.
    """
    ENGLISH = "en"
    TELUGU = "te"
    HINDI = "hi"
    KANNADA = "kn"
    TAMIL = "ta"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return self.value

    def to_speech_code(self) -> str:
        """
        Converts Language enum into SpeechRecognition BCP-47 locale code (e.g., 'te-IN').
        """
        speech_code_map: Dict[Language, str] = {
            Language.ENGLISH: "en-IN",
            Language.TELUGU: "te-IN",
            Language.HINDI: "hi-IN",
            Language.KANNADA: "kn-IN",
            Language.TAMIL: "ta-IN",
            Language.UNKNOWN: "en-IN",
        }
        return speech_code_map.get(self, "en-IN")

    @classmethod
    def from_code(cls, code_str: Optional[str]) -> "Language":
        """
        Constructs Language enum from ISO code string, SpeechRecognition locale code, or language name.
        """
        if not code_str:
            return cls.UNKNOWN

        clean = str(code_str).strip().lower()

        if clean in ("en", "en-in", "en-us", "english"):
            return cls.ENGLISH
        if clean in ("te", "te-in", "telugu"):
            return cls.TELUGU
        if clean in ("hi", "hi-in", "hindi"):
            return cls.HINDI
        if clean in ("kn", "kn-in", "kannada"):
            return cls.KANNADA
        if clean in ("ta", "ta-in", "tamil"):
            return cls.TAMIL
        if clean in ("unknown", "unk"):
            return cls.UNKNOWN

        # Attempt value matching
        for lang in cls:
            if lang.value == clean:
                return lang

        return cls.UNKNOWN
