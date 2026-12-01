"""
Unit tests for Language enum in Part 12.
"""

import unittest
from multilingual.language import Language


class TestLanguage(unittest.TestCase):
    """
    Test suite for Language enum values, BCP-47 locale code conversions, and string parsing.
    """

    def test_language_enum_values(self) -> None:
        """Verifies Language enum code values."""
        self.assertEqual(Language.ENGLISH.value, "en")
        self.assertEqual(Language.TELUGU.value, "te")
        self.assertEqual(Language.HINDI.value, "hi")
        self.assertEqual(Language.KANNADA.value, "kn")
        self.assertEqual(Language.TAMIL.value, "ta")
        self.assertEqual(Language.UNKNOWN.value, "unknown")

    def test_to_speech_code(self) -> None:
        """Verifies locale code conversion."""
        self.assertEqual(Language.ENGLISH.to_speech_code(), "en-IN")
        self.assertEqual(Language.TELUGU.to_speech_code(), "te-IN")
        self.assertEqual(Language.HINDI.to_speech_code(), "hi-IN")
        self.assertEqual(Language.KANNADA.to_speech_code(), "kn-IN")
        self.assertEqual(Language.TAMIL.to_speech_code(), "ta-IN")

    def test_from_code(self) -> None:
        """Verifies language construction from string codes."""
        self.assertEqual(Language.from_code("en"), Language.ENGLISH)
        self.assertEqual(Language.from_code("te-IN"), Language.TELUGU)
        self.assertEqual(Language.from_code("hindi"), Language.HINDI)
        self.assertEqual(Language.from_code("kn"), Language.KANNADA)
        self.assertEqual(Language.from_code("ta"), Language.TAMIL)
        self.assertEqual(Language.from_code("invalid_code"), Language.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
