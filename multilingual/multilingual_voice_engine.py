"""
Multilingual Voice Engine for Part 12 — Multilingual JARVIS Voice Engine.
Orchestrates Speech Recognition, Language Detection, Text Normalization, and AssistantCore Intent Parsing.
PURE SEMANTIC RESOLUTION ENGINE ONLY — ZERO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from typing import Any, Dict, Optional, Tuple
from assistant.assistant_core import AssistantCore
from assistant.assistant_intent import AssistantIntent
from assistant.assistant_request import AssistantRequest
from multilingual.language import Language
from multilingual.language_detector import LanguageDetector
from multilingual.language_normalizer import LanguageNormalizer
from utils.config_loader import load_config
from utils.logger import logger
from voice.voice_recognizer import VoiceRecognizer


class MultilingualVoiceEngine:
    """
    Multilingual Voice Resolution Engine.
    Converts audio speech and multilingual text into structured AssistantRequest models across
    English, Telugu, Hindi, Kannada, and Tamil.
    """

    def __init__(
        self,
        voice_recognizer: Optional[VoiceRecognizer] = None,
        assistant_core: Optional[AssistantCore] = None,
        config: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize MultilingualVoiceEngine with modular components and configuration.
        """
        if config is None:
            full_cfg = load_config()
            cfg_multi = full_cfg.get("multilingual", {})
            cfg_wake = full_cfg.get("voice_activation", {})
        else:
            cfg_multi = config.get("multilingual", {})
            cfg_wake = config.get("voice_activation", {})

        self.enabled: bool = bool(cfg_multi.get("enabled", True))
        self.language_mode: str = str(cfg_multi.get("language_mode", "AUTO")).upper().strip()
        self.default_language_str: str = str(cfg_multi.get("default_language", "en-IN"))
        self.language_detection_enabled: bool = bool(cfg_multi.get("language_detection_enabled", True))
        self.min_confidence: float = float(cfg_multi.get("minimum_language_confidence", 0.70))
        self.wake_word: str = str(cfg_wake.get("wake_word", "hey control")).lower().strip()

        self.voice_recognizer = (
            voice_recognizer if voice_recognizer is not None else VoiceRecognizer()
        )
        self.assistant_core = (
            assistant_core if assistant_core is not None else AssistantCore()
        )
        self.language_detector = LanguageDetector(min_confidence=0.30)
        self.language_normalizer = LanguageNormalizer()

        logger.info(
            f"MultilingualVoiceEngine initialized | enabled={self.enabled}, "
            f"mode='{self.language_mode}', default='{self.default_language_str}'"
        )

    def resolve_target_language(self, text: str, language_hint: Optional[str] = None) -> Tuple[Language, float]:
        """
        Resolves active Language enum and confidence based on mode, hint, and LanguageDetector.
        """
        # Explicit language hint
        if language_hint:
            lang = Language.from_code(language_hint)
            if lang != Language.UNKNOWN:
                return lang, 1.0

        # Mode overrides
        if self.language_mode == "ENGLISH":
            return Language.ENGLISH, 1.0
        if self.language_mode == "TELUGU":
            return Language.TELUGU, 1.0
        if self.language_mode == "HINDI":
            return Language.HINDI, 1.0
        if self.language_mode == "KANNADA":
            return Language.KANNADA, 1.0
        if self.language_mode == "TAMIL":
            return Language.TAMIL, 1.0

        # AUTO mode: Perform Language Detection
        detected_lang, conf = self.language_detector.detect_language(text)
        if detected_lang != Language.UNKNOWN:
            return detected_lang, conf

        # Fallback to default configured language
        default_lang = Language.from_code(self.default_language_str)
        return default_lang, 0.50

    def process_text(
        self, raw_text: Optional[str], language_hint: Optional[str] = None
    ) -> AssistantRequest:
        """
        Processes raw text input in any supported language into a structured AssistantRequest.

        Args:
            raw_text (Optional[str]): Raw natural-language input string.
            language_hint (Optional[str]): Optional language override hint.

        Returns:
            AssistantRequest: Structured semantic request.
        """
        if not raw_text or not raw_text.strip():
            return AssistantRequest(
                intent=AssistantIntent.NONE,
                original_text=raw_text if raw_text is not None else "",
                normalized_text="",
                confidence=0.0,
                is_safe=False,
            )

        text = raw_text.strip()
        lower_text = text.lower()

        # Check wake word filtering
        if lower_text == self.wake_word or lower_text == "control":
            return AssistantRequest(
                intent=AssistantIntent.NONE,
                original_text=text,
                normalized_text=self.wake_word,
                confidence=1.0,
                is_safe=True,
            )

        # Strip wake-word prefix if present
        if lower_text.startswith(self.wake_word + ", "):
            text = text[len(self.wake_word) + 2 :].strip()
        elif lower_text.startswith(self.wake_word + " "):
            text = text[len(self.wake_word) + 1 :].strip()

        # Resolve target language
        lang, lang_conf = self.resolve_target_language(text, language_hint=language_hint)

        # Normalize text via LanguageNormalizer
        norm_text = self.language_normalizer.normalize(text, lang)

        # Parse AssistantRequest via AssistantCore
        req = self.assistant_core.parse_request(norm_text, language=lang.value)

        # Re-attach original un-normalized text and detected language
        req.original_text = raw_text
        req.language = lang.value
        if lang_conf < self.min_confidence and lang != Language.ENGLISH and req.intent == AssistantIntent.UNKNOWN:
            req.confidence = round(lang_conf, 2)

        return req

    def process_voice(
        self, timeout: Optional[float] = None, language_code: Optional[str] = None
    ) -> AssistantRequest:
        """
        Captures microphone audio via VoiceRecognizer and converts speech to AssistantRequest.

        Args:
            timeout (Optional[float]): Listen timeout in seconds.
            language_code (Optional[str]): Custom BCP-47 locale code.

        Returns:
            AssistantRequest: Structured AssistantRequest model.
        """
        if not self.enabled:
            return AssistantRequest(
                intent=AssistantIntent.NONE,
                original_text="",
                normalized_text="",
                confidence=0.0,
                is_safe=False,
            )

        # Determine SpeechRecognition recognition language
        if language_code:
            rec_lang = language_code
        else:
            lang_enum = Language.from_code(self.language_mode)
            rec_lang = lang_enum.to_speech_code() if lang_enum != Language.UNKNOWN else self.default_language_str

        # Temporarily set recognizer language for capture
        orig_lang = getattr(self.voice_recognizer, "language", "en-IN")
        try:
            self.voice_recognizer.language = rec_lang
            cmd = self.voice_recognizer.listen_and_recognize(timeout=timeout)
        finally:
            self.voice_recognizer.language = orig_lang

        if not cmd or not cmd.raw_text:
            return AssistantRequest(
                intent=AssistantIntent.NONE,
                original_text="",
                normalized_text="",
                confidence=0.0,
                is_safe=False,
            )

        return self.process_text(cmd.raw_text, language_hint=rec_lang)
