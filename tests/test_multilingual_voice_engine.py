"""
Unit tests for MultilingualVoiceEngine in Part 12 — Multilingual JARVIS Voice Engine.
Tests resolution of multilingual commands across English, Telugu, Hindi, Kannada, Tamil,
wake-word activation, mixed-language input, and backwards compatibility.
"""

import unittest
from assistant.assistant_intent import AssistantIntent
from multilingual.language import Language
from multilingual.multilingual_voice_engine import MultilingualVoiceEngine
from voice.voice_command import VoiceCommand, VoiceCommandType


class TestMultilingualVoiceEngine(unittest.TestCase):
    """
    Test suite for MultilingualVoiceEngine text resolution and SpeechRecognition integration.
    """

    def setUp(self) -> None:
        self.engine = MultilingualVoiceEngine()

    def test_english_commands(self) -> None:
        """Verifies English commands resolution."""
        req_dl = self.engine.process_text("Download this")
        self.assertEqual(req_dl.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req_dl.language, "en")

        req_srch = self.engine.process_text("Search for Java internships")
        self.assertEqual(req_srch.intent, AssistantIntent.SEARCH)

        req_scroll = self.engine.process_text("Scroll down")
        self.assertEqual(req_scroll.intent, AssistantIntent.SCROLL_DOWN)

        req_ss = self.engine.process_text("Take a screenshot")
        self.assertEqual(req_ss.intent, AssistantIntent.TAKE_SCREENSHOT)

    def test_telugu_commands(self) -> None:
        """Verifies Telugu commands resolution."""
        req_dl = self.engine.process_text("దీన్ని డౌన్లోడ్ చేయి")
        self.assertEqual(req_dl.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req_dl.language, "te")

        req_srch = self.engine.process_text("జావా ఇంటర్న్షిప్ల కోసం వెతుకు")
        self.assertEqual(req_srch.intent, AssistantIntent.SEARCH)

        req_scroll = self.engine.process_text("కిందికి స్క్రోల్ చేయి")
        self.assertEqual(req_scroll.intent, AssistantIntent.SCROLL_DOWN)

        req_ss = self.engine.process_text("స్క్రీన్షాట్ తీసుకో")
        self.assertEqual(req_ss.intent, AssistantIntent.TAKE_SCREENSHOT)

    def test_hindi_commands(self) -> None:
        """Verifies Hindi commands resolution."""
        req_dl = self.engine.process_text("इसे डाउनलोड करो")
        self.assertEqual(req_dl.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req_dl.language, "hi")

        req_srch = self.engine.process_text("जावा इंटर्नशिप खोजो")
        self.assertEqual(req_srch.intent, AssistantIntent.SEARCH)

        req_scroll = self.engine.process_text("नीचे स्क्रॉल करो")
        self.assertEqual(req_scroll.intent, AssistantIntent.SCROLL_DOWN)

        req_ss = self.engine.process_text("स्क्रीनशॉट लो")
        self.assertEqual(req_ss.intent, AssistantIntent.TAKE_SCREENSHOT)

    def test_kannada_commands(self) -> None:
        """Verifies Kannada commands resolution."""
        req_dl = self.engine.process_text("ಇದನ್ನು ಡೌನ್ಲೋಡ್ ಮಾಡು")
        self.assertEqual(req_dl.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req_dl.language, "kn")

        req_srch = self.engine.process_text("ಜಾವಾ ಇಂಟರ್ನ್ಶಿಪ್ ಹುಡುಕು")
        self.assertEqual(req_srch.intent, AssistantIntent.SEARCH)

        req_scroll = self.engine.process_text("ಕೆಳಗೆ ಸ್ಕ್ರೋಲ್ ಮಾಡು")
        self.assertEqual(req_scroll.intent, AssistantIntent.SCROLL_DOWN)

        req_ss = self.engine.process_text("ಸ್ಕ್ರೀನ್ಶಾಟ್ ತೆಗೆದುಕೊ")
        self.assertEqual(req_ss.intent, AssistantIntent.TAKE_SCREENSHOT)

    def test_tamil_commands(self) -> None:
        """Verifies Tamil commands resolution."""
        req_dl = self.engine.process_text("இதை டவுன்லோட் செய்")
        self.assertEqual(req_dl.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req_dl.language, "ta")

        req_srch = self.engine.process_text("ஜாவா இன்டர்ன்ஷிப்பை தேடு")
        self.assertEqual(req_srch.intent, AssistantIntent.SEARCH)

        req_scroll = self.engine.process_text("கீழே ஸ்க்ரோல் செய்")
        self.assertEqual(req_scroll.intent, AssistantIntent.SCROLL_DOWN)

        req_ss = self.engine.process_text("ஸ்கிரீன்ஷாட் எடு")
        self.assertEqual(req_ss.intent, AssistantIntent.TAKE_SCREENSHOT)

    def test_wake_word_handling(self) -> None:
        """Verifies wake-word + command vs wake-word only input."""
        req_wake_only = self.engine.process_text("hey control")
        self.assertEqual(req_wake_only.intent, AssistantIntent.NONE)

        req_wake_cmd = self.engine.process_text("Hey Control, scroll down")
        self.assertEqual(req_wake_cmd.intent, AssistantIntent.SCROLL_DOWN)

    def test_mixed_language_input(self) -> None:
        """Verifies Tang-language mixed input (e.g. 'ఈ file download చేయి')."""
        req_mixed = self.engine.process_text("ఈ file download చేయి")
        self.assertEqual(req_mixed.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req_mixed.language, "te")

    def test_empty_input(self) -> None:
        """Verifies empty input produces AssistantIntent.NONE."""
        req = self.engine.process_text("")
        self.assertEqual(req.intent, AssistantIntent.NONE)

    def test_backward_compatibility(self) -> None:
        """Verifies existing English direct commands remain compatible."""
        req_click = self.engine.process_text("left click")
        self.assertEqual(req_click.intent, AssistantIntent.CLICK)

        req_copy = self.engine.process_text("copy")
        self.assertEqual(req_copy.intent, AssistantIntent.COPY_TEXT)


if __name__ == "__main__":
    unittest.main()
