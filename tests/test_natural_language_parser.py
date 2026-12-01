"""
Unit Tests for NaturalLanguageParser in Part 13 — Natural Language Intent Understanding.
Tests master parsing pipeline, multi-step command detection, confidence thresholds,
ambiguous commands, conversational input, response generation, and backwards compatibility.
PURE TEST SUITE — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
from assistant.natural_language_parser import NaturalLanguageParser
from assistant.assistant_intent import AssistantIntent, RiskLevel
from assistant.assistant_request import AssistantRequest
from assistant.assistant_response import AssistantResponse


class TestNaturalLanguageParser(unittest.TestCase):
    """
    Test suite for NaturalLanguageParser unified NLU framework.
    """

    def setUp(self) -> None:
        self.parser = NaturalLanguageParser()

    def test_single_clause_parsing_examples(self) -> None:
        """Verifies parsing of standard single-clause natural language variations."""
        req1 = self.parser.parse("please download this file")
        self.assertEqual(req1.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req1.target, "CURRENT_ITEM")
        self.assertEqual(req1.risk_level, RiskLevel.CONFIRMATION_REQUIRED)

        req2 = self.parser.parse("can you launch chrome")
        self.assertEqual(req2.intent, AssistantIntent.OPEN_APPLICATION)
        self.assertEqual(req2.parameters.get("application"), "Chrome")

        req3 = self.parser.parse("search for java tutorials")
        self.assertEqual(req3.intent, AssistantIntent.SEARCH)
        self.assertEqual(req3.parameters.get("query"), "java tutorials")

        req4 = self.parser.parse("create a folder called projects")
        self.assertEqual(req4.intent, AssistantIntent.CREATE_FOLDER)
        self.assertEqual(req4.parameters.get("folder_name"), "projects")

    def test_multi_step_command_detection(self) -> None:
        """Verifies multi-step detection for multi-action sentences."""
        multi_phrases = [
            "open chrome and search for java",
            "download this file and move it to documents",
            "open chrome then search for spring boot",
        ]
        for phrase in multi_phrases:
            req = self.parser.parse(phrase)
            self.assertTrue(req.is_multi_step, f"Failed multi-step detection for: {phrase}")
            self.assertGreaterEqual(len(req.steps_preview), 2)
            self.assertIn("intent", req.steps_preview[0])
            self.assertIn("intent", req.steps_preview[1])

    def test_ambiguous_and_unknown_commands(self) -> None:
        """Verifies ambiguous and unknown commands return UNKNOWN intent with confidence 0.0."""
        unknown_inputs = [
            "do something interesting",
            "make my laptop smart",
            "handle this",
            "do whatever you think is best",
        ]
        for inp in unknown_inputs:
            req = self.parser.parse(inp)
            self.assertEqual(req.intent, AssistantIntent.UNKNOWN)
            self.assertEqual(req.confidence, 0.0)
            self.assertFalse(req.is_safe)

    def test_conversational_and_wake_word_input(self) -> None:
        """Verifies conversational input maps to CONVERSATION and wake word maps to NONE."""
        req_hello = self.parser.parse("hello")
        self.assertEqual(req_hello.intent, AssistantIntent.CONVERSATION)

        req_wake = self.parser.parse("hey control")
        self.assertEqual(req_wake.intent, AssistantIntent.NONE)

    def test_response_generation(self) -> None:
        """Verifies creation of AssistantResponse objects for successful and unresolved requests."""
        req_valid = self.parser.parse("please download this file")
        resp_valid = self.parser.create_response(req_valid)
        self.assertTrue(resp_valid.success)
        self.assertIn("Understood", resp_valid.message)

        req_unknown = self.parser.parse("do something interesting")
        resp_unknown = self.parser.create_response(req_unknown)
        self.assertFalse(resp_unknown.success)
        self.assertIn("Could not determine", resp_unknown.message)

    def test_multilingual_canonical_compatibility(self) -> None:
        """Verifies that normalized text passed from Part 12 multilingual engine is processed seamlessly."""
        # Simulated Part 12 output for Telugu "దీన్ని డౌన్లోడ్ చేయి" -> "download this"
        req_telugu = self.parser.parse("download this", language="te")
        self.assertEqual(req_telugu.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req_telugu.language, "te")
        self.assertEqual(req_telugu.target, "CURRENT_ITEM")

        # Simulated Part 12 output for Hindi "इसे डाउनलोड करो" -> "download this"
        req_hindi = self.parser.parse("download this", language="hi")
        self.assertEqual(req_hindi.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req_hindi.language, "hi")

    def test_safety_no_forbidden_imports(self) -> None:
        """Verifies source code of natural_language_parser contains no OS execution or pyautogui imports."""
        import assistant.natural_language_parser as module
        src = inspect.getsource(module)
        forbidden = ["pyautogui", "subprocess", "os.system", "eval(", "exec("]
        for term in forbidden:
            self.assertNotIn(term, src, f"Forbidden term '{term}' found in natural_language_parser module!")


if __name__ == "__main__":
    unittest.main()
