"""
Language Detector Module for Part 12 — Multilingual JARVIS Voice Engine.
Deterministic Script & Character Set Language Detector supporting English, Telugu, Hindi, Kannada, Tamil.
PURE CLASSIFICATION ONLY — NO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from typing import Dict, Optional, Tuple
from multilingual.language import Language
from utils.logger import logger


class LanguageDetector:
    """
    Deterministic Unicode Script Language Detector.
    Analyzes text character sets to classify input language and calculate confidence scores.
    Handles pure script text and mixed-language / Tang-language strings (e.g., 'Java file download చేయి').
    """

    # Unicode Character Ranges for Supported Scripts
    SCRIPT_RANGES: Dict[Language, Tuple[int, int]] = {
        Language.TELUGU: (0x0C00, 0x0C7F),
        Language.KANNADA: (0x0C80, 0x0CFF),
        Language.TAMIL: (0x0B80, 0x0BFF),
        Language.HINDI: (0x0900, 0x097F),
    }

    def __init__(self, min_confidence: float = 0.40) -> None:
        """
        Initialize LanguageDetector with minimum confidence threshold.
        """
        self.min_confidence = min_confidence

    def detect_language(self, text: Optional[str]) -> Tuple[Language, float]:
        """
        Detect language of provided text string using character script distribution.

        Args:
            text (Optional[str]): Input text string.

        Returns:
            Tuple[Language, float]: (Detected Language enum, Confidence score 0.0 - 1.0)
        """
        if not text or not text.strip():
            return Language.UNKNOWN, 0.0

        clean_text = text.strip()

        # Count character occurrences in each script
        counts: Dict[Language, int] = {
            Language.TELUGU: 0,
            Language.KANNADA: 0,
            Language.TAMIL: 0,
            Language.HINDI: 0,
            Language.ENGLISH: 0,
        }

        total_letters = 0

        for char in clean_text:
            code = ord(char)

            # Ignore whitespace, digits, common punctuation
            if char.isspace() or char.isdigit() or char in ".,!?-_\":;()[]{}'/\\":
                continue

            # Check Indic Unicode Script Ranges
            matched_script = False
            for lang, (start, end) in self.SCRIPT_RANGES.items():
                if start <= code <= end:
                    counts[lang] += 1
                    matched_script = True
                    total_letters += 1
                    break

            if not matched_script:
                # Check Latin / English Range (A-Z, a-z)
                if (0x0041 <= code <= 0x005A) or (0x0061 <= code <= 0x007A):
                    counts[Language.ENGLISH] += 1
                    total_letters += 1

        if total_letters == 0:
            return Language.UNKNOWN, 0.0

        # Find dominant language script
        dominant_lang = max(counts, key=counts.get)
        dominant_count = counts[dominant_lang]

        if dominant_count == 0:
            return Language.UNKNOWN, 0.0

        confidence = dominant_count / float(total_letters)

        # For mixed Tang-language strings (e.g., 'Java file download చేయి'),
        # if an Indic script is present alongside English, prefer the Indic script as dominant language
        indic_langs = [Language.TELUGU, Language.HINDI, Language.KANNADA, Language.TAMIL]
        has_indic = any(counts[lang] > 0 for lang in indic_langs)

        if has_indic and dominant_lang == Language.ENGLISH:
            # Re-evaluate among Indic scripts
            indic_dominant = max(indic_langs, key=lambda l: counts[l])
            if counts[indic_dominant] >= 2 or (counts[indic_dominant] / float(total_letters)) >= 0.15:
                dominant_lang = indic_dominant
                # Confidence reflects presence of domain language intent
                confidence = round(max(0.60, counts[indic_dominant] / float(total_letters)), 2)

        if confidence < self.min_confidence and dominant_lang == Language.ENGLISH and total_letters < 3:
            return Language.UNKNOWN, round(confidence, 2)

        logger.debug(f"LanguageDetector: '{clean_text}' -> {dominant_lang.value} (conf={confidence:.2f})")
        return dominant_lang, round(confidence, 2)
