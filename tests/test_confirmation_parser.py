"""
Unit tests for ConfirmationParser and Multilingual Approval (Part 18).
"""

import unittest
from confirmation.confirmation_parser import ConfirmationParser, ConfirmationResponseType, parse_confirmation_response


class TestConfirmationParser(unittest.TestCase):
    """
    Test suite for ConfirmationParser.
    """

    def test_english_approval(self):
        self.assertEqual(parse_confirmation_response("yes"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("YES PLEASE"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("confirm"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("proceed"), ConfirmationResponseType.APPROVE)

    def test_english_rejection(self):
        self.assertEqual(parse_confirmation_response("no"), ConfirmationResponseType.REJECT)
        self.assertEqual(parse_confirmation_response("cancel"), ConfirmationResponseType.REJECT)
        self.assertEqual(parse_confirmation_response("stop!"), ConfirmationResponseType.REJECT)
        self.assertEqual(parse_confirmation_response("do not proceed"), ConfirmationResponseType.REJECT)

    def test_telugu_confirmation(self):
        self.assertEqual(parse_confirmation_response("అవును"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("నిర్ధారించు"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("వద్దు"), ConfirmationResponseType.REJECT)

    def test_hindi_confirmation(self):
        self.assertEqual(parse_confirmation_response("हाँ"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("पुष्टि करो"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("नहीं"), ConfirmationResponseType.REJECT)

    def test_kannada_confirmation(self):
        self.assertEqual(parse_confirmation_response("ಹೌದು"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("ದೃಢೀಕರಿಸಿ"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("ಬೇಡ"), ConfirmationResponseType.REJECT)

    def test_tamil_confirmation(self):
        self.assertEqual(parse_confirmation_response("ஆம்"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("உறுதிப்படுத்து"), ConfirmationResponseType.APPROVE)
        self.assertEqual(parse_confirmation_response("வேண்டாம்"), ConfirmationResponseType.REJECT)

    def test_ambiguous_responses(self):
        self.assertEqual(parse_confirmation_response("maybe"), ConfirmationResponseType.AMBIGUOUS)
        self.assertEqual(parse_confirmation_response("I think so"), ConfirmationResponseType.AMBIGUOUS)
        self.assertEqual(parse_confirmation_response("what will happen?"), ConfirmationResponseType.AMBIGUOUS)
        self.assertEqual(parse_confirmation_response("not sure"), ConfirmationResponseType.AMBIGUOUS)

    def test_empty_responses(self):
        self.assertEqual(parse_confirmation_response(""), ConfirmationResponseType.EMPTY)
        self.assertEqual(parse_confirmation_response(None), ConfirmationResponseType.EMPTY)


if __name__ == "__main__":
    unittest.main()
