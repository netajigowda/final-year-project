"""
Unit tests for LanguageNormalizer phrase translation class in Part 12.
"""

import unittest
from multilingual.language import Language
from multilingual.language_normalizer import LanguageNormalizer


class TestLanguageNormalizer(unittest.TestCase):
    """
    Test suite for LanguageNormalizer semantic translation across English, Telugu, Hindi, Kannada, Tamil,
    and Tang-language mixed strings.
    """

    def setUp(self) -> None:
        self.normalizer = LanguageNormalizer()

    def test_english_normalization(self) -> None:
        """Verifies English text normalization."""
        norm = self.normalizer.normalize("download this", Language.ENGLISH)
        self.assertEqual(norm, "download this")

    def test_telugu_normalization(self) -> None:
        """Verifies Telugu phrase normalization."""
        norm = self.normalizer.normalize("దీన్ని డౌన్లోడ్ చేయి", Language.TELUGU)
        self.assertEqual(norm, "download this")

    def test_hindi_normalization(self) -> None:
        """Verifies Hindi phrase normalization."""
        norm = self.normalizer.normalize("इसे डाउनलोड करो", Language.HINDI)
        self.assertEqual(norm, "download this")

    def test_kannada_normalization(self) -> None:
        """Verifies Kannada phrase normalization."""
        norm = self.normalizer.normalize("ಇದನ್ನು ಡೌನ್ಲೋಡ್ ಮಾಡು", Language.KANNADA)
        self.assertEqual(norm, "download this")

    def test_tamil_normalization(self) -> None:
        """Verifies Tamil phrase normalization."""
        norm = self.normalizer.normalize("இதை டவுன்லோட் செய்", Language.TAMIL)
        self.assertEqual(norm, "download this")

    def test_tang_language_normalization(self) -> None:
        """Verifies mixed Tang-language phrase normalization (e.g. 'ఈ file download చేయి')."""
        norm = self.normalizer.normalize("ఈ file download చేయి", Language.TELUGU)
        self.assertEqual(norm, "download this file")


if __name__ == "__main__":
    unittest.main()
