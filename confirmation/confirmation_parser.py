"""
Confirmation Response Parser for Part 18 — User Confirmation Manager.
Provides deterministic, audit-friendly response parsing across English, Telugu, Hindi, Kannada, and Tamil.
PURE DECISION LOGIC ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import re
from enum import Enum
from typing import Optional, Set


class ConfirmationResponseType(Enum):
    """
    Parsed confirmation response category.
    """
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    AMBIGUOUS = "AMBIGUOUS"
    EMPTY = "EMPTY"

    def __str__(self) -> str:
        return self.value


class ConfirmationParser:
    """
    Deterministic multilingual parser evaluating user spoken or typed confirmation responses.
    """

    # Explicit approval tokens across English, Telugu, Hindi, Kannada, Tamil
    EXPLICIT_APPROVE_PHRASES: Set[str] = {
        # English
        "yes", "yes please", "confirm", "approve", "proceed", "do it", "go ahead", "yep", "yeah",
        # Telugu
        "అవును", "నిర్ధారించు", "సరే చేయి", "ముందుకెళ్ళు", "అవును చేయండి",
        # Hindi
        "हाँ", "हा", "पुष्टि करो", "मंजूर", "आगे बढ़ो", "हाँ करो",
        # Kannada
        "ಹೌದು", "ದೃಢೀಕರಿಸಿ", "ಮುಂದುವರಿಸಿ",
        # Tamil
        "ஆம்", "உறுதிப்படுத்து", "தொடரவும்",
    }

    # Explicit rejection tokens across English, Telugu, Hindi, Kannada, Tamil
    EXPLICIT_REJECT_PHRASES: Set[str] = {
        # English
        "no", "cancel", "reject", "stop", "don't do it", "do not proceed", "nope", "dont do it", "abort",
        # Telugu
        "వద్దు", "రద్దు", "ఆపు", "రద్దు చేయి",
        # Hindi
        "नहीं", "नही", "रद्द करो", "रोको", "नहीं करो",
        # Kannada
        "ಬೇಡ", "ರದ್ದುಮಾಡಿ", "ನಿಲ್ಲಿಸಿ",
        # Tamil
        "வேண்டாம்", "ரத்து செய்", "நிறுத்து",
    }

    @classmethod
    def parse(cls, text: Optional[str]) -> ConfirmationResponseType:
        """
        Parses a response text string and returns a ConfirmationResponseType.
        """
        if not text or not str(text).strip():
            return ConfirmationResponseType.EMPTY

        # Clean string: strip, lowercase, strip trailing punctuation
        cleaned = str(text).strip().lower()
        cleaned = re.sub(r"[^\w\s\u0C00-\u0C7F\u0900-\u097F\u0C80-\u0CFF\u0B80-\u0BFF]", "", cleaned).strip()

        if not cleaned:
            return ConfirmationResponseType.EMPTY

        # Exact match checks
        if cleaned in cls.EXPLICIT_APPROVE_PHRASES:
            return ConfirmationResponseType.APPROVE

        if cleaned in cls.EXPLICIT_REJECT_PHRASES:
            return ConfirmationResponseType.REJECT

        # Sub-phrase prefix/word checks
        words = cleaned.split()
        if len(words) == 1:
            w = words[0]
            if w in cls.EXPLICIT_APPROVE_PHRASES:
                return ConfirmationResponseType.APPROVE
            if w in cls.EXPLICIT_REJECT_PHRASES:
                return ConfirmationResponseType.REJECT

        # Check for explicit phrases in text using word boundaries
        for app_phrase in cls.EXPLICIT_APPROVE_PHRASES:
            pattern = r'\b' + re.escape(app_phrase) + r'\b'
            if re.search(pattern, cleaned):
                # Ensure it is not preceded by negation like 'not'
                if not re.search(r'\b(not|dont|don\'t|no)\b', cleaned):
                    return ConfirmationResponseType.APPROVE

        for rej_phrase in cls.EXPLICIT_REJECT_PHRASES:
            pattern = r'\b' + re.escape(rej_phrase) + r'\b'
            if re.search(pattern, cleaned):
                return ConfirmationResponseType.REJECT

        # Ambiguous responses ("maybe", "I think so", "okay?", "what will happen?")
        return ConfirmationResponseType.AMBIGUOUS



def parse_confirmation_response(text: Optional[str]) -> ConfirmationResponseType:
    """
    Convenience function wrapping ConfirmationParser.parse.
    """
    return ConfirmationParser.parse(text)
