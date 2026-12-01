"""
Language Normalizer Module for Part 12 — Multilingual JARVIS Voice Engine.
Maps multilingual speech text in English, Telugu, Hindi, Kannada, Tamil, and Tang-language mixed strings
into clean canonical semantic statements for AssistantCore.
PURE SEMANTIC TRANSLATION & PATTERN MAPPING ONLY — NO OS ACTIONS OR PYAUTOGUI IMPORTS.
"""

import re
from typing import Dict, List, Optional, Tuple
from multilingual.language import Language
from utils.logger import logger


class LanguageNormalizer:
    """
    Multilingual Semantic Text Normalizer.
    Translates language-specific phrasing into canonical English semantic equivalents
    for consumption by AssistantCore.
    """

    # Direct phrase mappings per language to canonical English phrasing
    PHRASE_MAPPINGS: Dict[Language, List[Tuple[str, str]]] = {
        Language.TELUGU: [
            # Download
            (r"దీన్ని\s+డౌన్లోడ్\s+చేయి", "download this"),
            (r"ఈ\s+ఫైల్\s+డౌన్లోడ్\s+చేయి", "download this file"),
            (r"డౌన్లోడ్\s+చేయి", "download this"),
            # Search
            (r"(.+?)\s+కోసం\s+వెతుకు", r"search for \1"),
            (r"(.+?)\s+వెతుకు", r"search for \1"),
            (r"(.+?)\s+శోధించు", r"search for \1"),
            # Navigation
            (r"కిందికి\s+స్క్రోల్\s+చేయి", "scroll down"),
            (r"కిందకి\s+స్క్రోల్\s+చేయి", "scroll down"),
            (r"కిందికి\s+జరుపు", "scroll down"),
            (r"పైకి\s+స్క్రోల్\s+చేయి", "scroll up"),
            (r"పైకి\s+జరుపు", "scroll up"),
            # Screenshot
            (r"స్క్రీన్షాట్\s+తీసుకో", "take a screenshot"),
            (r"స్క్రీన్\s+షాట్\s+తీసుకో", "take a screenshot"),
            # Open
            (r"(.+?)\s+ఓపెన్\s+చేయి", r"open \1"),
            (r"(.+?)\s+తేరుకో", r"open \1"),
            # Delete
            (r"దీన్ని\s+తొలగించు", "delete this file"),
            (r"ఈ\s+ఫైల్\s+తొలగించు", "delete this file"),
            (r"డిలీట్\s+చేయి", "delete this file"),
            # System Info (Part 23)
            (r"నా\s+బ్యాటరీ\s+ఎంత\s+శాతం\s+ఉంది", "what is my battery percentage"),
            (r"బ్యాటరీ\s+ఎంత\s+ఉంది", "what is my battery percentage"),
            (r"నా\s+రామ్\s+ఎంత\s+ఉంది", "what is my ram usage"),
            (r"నా\s+సీపీయూ\s+ఎంత\s+ఉంది", "what is my cpu usage"),
            # Stop Control
            (r"ఆపు", "stop control"),
            (r"నిలిపివేయి", "stop control"),
        ],
        Language.HINDI: [
            # Download
            (r"इसे\s+डाउनलोड\s+करो", "download this"),
            (r"इस\s+फ़ाइल\s+को\s+डाउनलोड\s+करो", "download this file"),
            (r"डाउनलोड\s+करो", "download this"),
            # Search
            (r"(.+?)\s+के\s+लिए\s+خोजो", r"search for \1"),
            (r"(.+?)\s+खोजो", r"search for \1"),
            (r"(.+?)\s+तलाश\s+करो", r"search for \1"),
            # Navigation
            (r"नीचे\s+स्क्रॉल\s+करो", "scroll down"),
            (r"नीचे\s+करो", "scroll down"),
            (r"ऊपर\s+स्क्रॉल\s+करो", "scroll up"),
            (r"ऊपर\s+करो", "scroll up"),
            # Screenshot
            (r"स्क्रीनशॉट\s+लो", "take a screenshot"),
            (r"स्क्रीनशॉट\s+खींचो", "take a screenshot"),
            # Open
            (r"(.+?)\s+खोलो", r"open \1"),
            (r"(.+?)\s+ओपन\s+करो", r"open \1"),
            # Delete
            (r"इसे\s+हटाओ", "delete this file"),
            (r"इस\s+फ़ाइल\s+को\s+हटाओ", "delete this file"),
            (r"डिलीट\s+करो", "delete this file"),
            # Stop Control
            (r"रुको", "stop control"),
            (r"बंद\s+करो", "stop control"),
        ],
        Language.KANNADA: [
            # Download
            (r"ಇದನ್ನು\s+ಡೌನ್ಲೋಡ್\s+ಮಾಡು", "download this"),
            (r"ಈ\s+ಫೈಲ್\s+ಡೌನ್ಲೋಡ್\s+ಮಾಡು", "download this file"),
            (r"ಡೌನ್ಲೋಡ್\s+ಮಾಡು", "download this"),
            # Search
            (r"(.+?)\s+ಹುಡುಕು", r"search for \1"),
            (r"(.+?)\s+ಶೋಧಿಸು", r"search for \1"),
            # Navigation
            (r"ಕೆಳಗೆ\s+ಸ್ಕ್ರೋಲ್\s+ಮಾಡು", "scroll down"),
            (r"ಕೆಳಗೆ\s+ಮಾಡು", "scroll down"),
            (r"ಮೇಲೆ\s+ಸ್ಕ್ರೋಲ್\s+ಮಾಡು", "scroll up"),
            (r"ಮೇಲೆ\s+ಮಾಡು", "scroll up"),
            # Screenshot
            (r"ಸ್ಕ್ರೀನ್ಶಾಟ್\s+ತೆಗೆದುಕೊ", "take a screenshot"),
            (r"ಸ್ಕ್ರೀನ್ಶಾಟ್\s+ತೆಗಿ", "take a screenshot"),
            # Open
            (r"(.+?)\s+ತೆರೆ", r"open \1"),
            (r"(.+?)\s+ಓಪನ್\s+ಮಾಡು", r"open \1"),
            # Delete
            (r"ಇದನ್ನು\s+ಅಳಿಸು", "delete this file"),
            (r"ಅಳಿಸು", "delete this file"),
            (r"ಡಿಲೀಟ್\s+ಮಾಡು", "delete this file"),
            # Stop Control
            (r"ನಿಲ್ಲಿಸು", "stop control"),
            (r"ಸ್ಟಾಪ್", "stop control"),
        ],
        Language.TAMIL: [
            # Download
            (r"இதை\s+டவுன்லோட்\s+செய்", "download this"),
            (r"இந்த\s+கோப்பை\s+டவுன்லோட்\s+செய்", "download this file"),
            (r"டவுன்லோட்\s+செய்", "download this"),
            # Search
            (r"(.+?)\s+தேடு", r"search for \1"),
            (r"(.+?)\s+தேடுங்கள்", r"search for \1"),
            # Navigation
            (r"கீழே\s+ஸ்க்ரோல்\s+செய்", "scroll down"),
            (r"கீழே\s+போ", "scroll down"),
            (r"மேலே\s+ஸ்க்ரோல்\s+செய்", "scroll up"),
            (r"மேலே\s+போ", "scroll up"),
            # Screenshot
            (r"ஸ்கிரீன்ஷாட்\s+எடு", "take a screenshot"),
            # Open
            (r"(.+?)\s+திற", r"open \1"),
            (r"(.+?)\s+ஓபன்\s+செய்", r"open \1"),
            # Delete
            (r"இதை\s+நீக்கு", "delete this file"),
            (r"நீக்கு", "delete this file"),
            (r"டெலிட்\s+செய்", "delete this file"),
            # Stop Control
            (r"நிறுத்து", "stop control"),
        ],
    }

    # Common Tang-language mixed English-Indic rules
    TANG_PATTERNS: List[Tuple[str, str]] = [
        (r"^(?:ఈ|इस|ಈ|இந்த)\s+file\s+download\s*(?:చేయి|करो|ಮಾಡು|செய்)?$", "download this file"),
        (r"^(?:ఈ|इस|ಈ|இந்த)\s+download\s*(?:చేయి|करो|ಮಾಡು|செய்)?$", "download this"),
        (r"^(?:ఈ|इस|ಈ|இந்த)\s+folder\s+open\s*(?:చేయి|करो|ಮಾಡು|செய்)?$", "open folder"),
        (r"^(?:ఈ|इस|ಈ|இந்த)\s+file\s+delete\s*(?:చేయి|करो|ಮಾಡು|செய்)?$", "delete this file"),
        (r"(.+?)\s+search\s*(?:చేయి|करो|ಮಾಡು|செய்)?$", r"search for \1"),
    ]

    def normalize(self, text: Optional[str], language: Language) -> str:
        """
        Normalizes multilingual text into canonical English phrasing for AssistantCore.

        Args:
            text (Optional[str]): Speech text in any supported language.
            language (Language): Detected or hint Language enum.

        Returns:
            str: Normalized canonical English semantic string.
        """
        if not text or not text.strip():
            return ""

        clean = text.strip()

        # If language is English, return cleaned text directly
        if language == Language.ENGLISH:
            return clean

        # Check Tang-language mixed input patterns first
        for pattern, replacement in self.TANG_PATTERNS:
            if re.search(pattern, clean, re.IGNORECASE):
                res = re.sub(pattern, replacement, clean, flags=re.IGNORECASE).strip()
                logger.debug(f"LanguageNormalizer (Tang): '{clean}' -> '{res}'")
                return res

        # Check direct language pattern mappings
        mappings = self.PHRASE_MAPPINGS.get(language, [])
        for pattern, replacement in mappings:
            if re.search(pattern, clean):
                res = re.sub(pattern, replacement, clean).strip()
                logger.debug(f"LanguageNormalizer ({language.value}): '{clean}' -> '{res}'")
                return res

        # Fallback: Check all language phrase mappings if specified language did not match
        for lang, map_list in self.PHRASE_MAPPINGS.items():
            if lang == language:
                continue
            for pattern, replacement in map_list:
                if re.search(pattern, clean):
                    res = re.sub(pattern, replacement, clean).strip()
                    logger.debug(f"LanguageNormalizer (Cross-{lang.value}): '{clean}' -> '{res}'")
                    return res

        return clean
