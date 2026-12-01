"""
Multilingual JARVIS Voice Package for Part 12 — Multilingual Voice Engine.
Exports Language, LanguageDetector, LanguageNormalizer, and MultilingualVoiceEngine.
"""

from multilingual.language import Language
from multilingual.language_detector import LanguageDetector
from multilingual.language_normalizer import LanguageNormalizer
from multilingual.multilingual_voice_engine import MultilingualVoiceEngine

__all__ = [
    "Language",
    "LanguageDetector",
    "LanguageNormalizer",
    "MultilingualVoiceEngine",
]
