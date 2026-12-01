"""
Unit tests for LanguageDetector script analysis class in Part 12.
"""

import unittest
from multilingual.language import Language
from multilingual.language_detector import LanguageDetector


class TestLanguageDetector(unittest.TestCase):
    """
    Test suite for LanguageDetector script classification across English, Telugu, Hindi, Kannada, Tamil,
    and mixed-language Tang-language strings.
    """

    def setUp(self) -> None:
        self.detector = LanguageDetector()

    def test_english_detection(self) -> None:
        """Verifies English language detection."""
        lang, conf = self.detector.detect_language("Download this file")
        self.assertEqual(lang, Language.ENGLISH)
        self.assertGreaterEqual(conf, 0.70)

    def test_telugu_detection(self) -> None:
        """Verifies Telugu language detection."""
        lang, conf = self.detector.detect_language("దీన్ని డౌన్లోడ్ చేయి")
        self.assertEqual(lang, Language.TELUGU)
        self.assertGreaterEqual(conf, 0.70)

    def test_hindi_detection(self) -> None:
        """Verifies Hindi language detection."""
        lang, conf = self.detector.detect_language("इसे डाउनलोड करो")
        self.assertEqual(lang, Language.HINDI)
        self.assertGreaterEqual(conf, 0.70)

    def test_kannada_detection(self) -> None:
        """Verifies Kannada language detection."""
        lang, conf = self.detector.detect_language("ಇದನ್ನು ಡೌನ್ಲೋಡ್ ಮಾಡು")
        self.assertEqual(lang, Language.KANNADA)
        self.assertGreaterEqual(conf, 0.70)

    def test_tamil_detection(self) -> None:
        """Verifies Tamil language detection."""
        lang, conf = self.detector.detect_language("இதை டவுன்லோட் செய்")
        self.assertEqual(lang, Language.TAMIL)
        self.assertGreaterEqual(conf, 0.70)

    def test_mixed_telugu_english_detection(self) -> None:
        """Verifies mixed Tang-language detection (e.g. 'Java file download చేయి')."""
        lang, conf = self.detector.detect_language("Java file download చేయి")
        self.assertEqual(lang, Language.TELUGU)

    def test_unknown_empty_detection(self) -> None:
        """Verifies empty or symbol input produces Language.UNKNOWN."""
        lang1, conf1 = self.detector.detect_language("")
        self.assertEqual(lang1, Language.UNKNOWN)

        lang2, conf2 = self.detector.detect_language("12345 !!!")
        self.assertEqual(lang2, Language.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
