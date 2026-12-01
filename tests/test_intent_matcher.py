"""
Unit Tests for IntentMatcher in Part 13 — Natural Language Intent Understanding.
Tests text normalization, prefix stripping, semantic intent resolution,
confidence scoring, conversational phrasing, and wake word recognition.
PURE TEST SUITE — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
from assistant.intent_matcher import IntentMatcher, IntentMatchResult
from assistant.assistant_intent import AssistantIntent


class TestIntentMatcher(unittest.TestCase):
    """
    Test suite for IntentMatcher rule-based natural language intent recognition.
    """

    def setUp(self) -> None:
        self.matcher = IntentMatcher()

    def test_text_normalization_and_prefix_stripping(self) -> None:
        """Verifies text normalization strips conversational polite prefixes cleanly."""
        self.assertEqual(self.matcher.normalize_text("PLEASE download this"), "download this")
        self.assertEqual(self.matcher.normalize_text("can you open Chrome"), "open chrome")
        self.assertEqual(self.matcher.normalize_text("hey control search for python"), "search for python")
        self.assertEqual(self.matcher.normalize_text("could you take a screenshot"), "take a screenshot")

    def test_download_variations(self) -> None:
        """Verifies DOWNLOAD intent recognition across phrasing variations."""
        phrases = [
            "download this",
            "download this file",
            "please download this",
            "can you download this",
            "download the current file",
            "download this document",
            "hey control download this",
        ]
        for phrase in phrases:
            res = self.matcher.match(phrase)
            self.assertEqual(res.intent, AssistantIntent.DOWNLOAD, f"Failed for phrase: {phrase}")
            self.assertGreaterEqual(res.confidence, 0.85)

    def test_open_application_variations(self) -> None:
        """Verifies OPEN_APPLICATION intent recognition across phrasing variations."""
        phrases = [
            "open chrome",
            "launch chrome",
            "start chrome",
            "please open chrome",
            "can you launch chrome",
        ]
        for phrase in phrases:
            res = self.matcher.match(phrase)
            self.assertEqual(res.intent, AssistantIntent.OPEN_APPLICATION, f"Failed for phrase: {phrase}")
            self.assertGreaterEqual(res.confidence, 0.85)

    def test_search_variations(self) -> None:
        """Verifies SEARCH intent recognition across phrasing variations."""
        phrases = [
            "search for java tutorials",
            "look up java tutorials",
            "find information about java",
            "search the web for spring boot",
        ]
        for phrase in phrases:
            res = self.matcher.match(phrase)
            self.assertEqual(res.intent, AssistantIntent.SEARCH, f"Failed for phrase: {phrase}")
            self.assertGreaterEqual(res.confidence, 0.85)

    def test_file_operation_variations(self) -> None:
        """Verifies OPEN_FILE, FIND_FILE, CREATE_FOLDER, RENAME_FILE, MOVE_FILE intents."""
        self.assertEqual(self.matcher.match("open this file").intent, AssistantIntent.OPEN_FILE)
        self.assertEqual(self.matcher.match("find my resume").intent, AssistantIntent.FIND_FILE)
        self.assertEqual(self.matcher.match("create a folder").intent, AssistantIntent.CREATE_FOLDER)
        self.assertEqual(self.matcher.match("rename this file").intent, AssistantIntent.RENAME_FILE)
        self.assertEqual(self.matcher.match("move this file").intent, AssistantIntent.MOVE_FILE)

    def test_screen_and_navigation_variations(self) -> None:
        """Verifies SCREENSHOT, SCROLL, CLICK, NAVIGATE intents."""
        self.assertEqual(self.matcher.match("take a screenshot").intent, AssistantIntent.TAKE_SCREENSHOT)
        self.assertEqual(self.matcher.match("scroll downward").intent, AssistantIntent.SCROLL_DOWN)
        self.assertEqual(self.matcher.match("scroll upward").intent, AssistantIntent.SCROLL_UP)
        self.assertEqual(self.matcher.match("left click").intent, AssistantIntent.CLICK)
        self.assertEqual(self.matcher.match("open the context menu").intent, AssistantIntent.RIGHT_CLICK)
        self.assertEqual(self.matcher.match("double click").intent, AssistantIntent.DOUBLE_CLICK)
        self.assertEqual(self.matcher.match("take me back").intent, AssistantIntent.GO_BACK)
        self.assertEqual(self.matcher.match("next page").intent, AssistantIntent.GO_FORWARD)
        self.assertEqual(self.matcher.match("reload the page").intent, AssistantIntent.REFRESH)

    def test_media_and_volume_variations(self) -> None:
        """Verifies MEDIA and VOLUME intent variations."""
        self.assertEqual(self.matcher.match("play the music").intent, AssistantIntent.PLAY_MEDIA)
        self.assertEqual(self.matcher.match("pause the music").intent, AssistantIntent.PAUSE_MEDIA)
        self.assertEqual(self.matcher.match("turn up volume").intent, AssistantIntent.VOLUME_UP)
        self.assertEqual(self.matcher.match("turn down volume").intent, AssistantIntent.VOLUME_DOWN)
        self.assertEqual(self.matcher.match("mute").intent, AssistantIntent.MUTE)
        self.assertEqual(self.matcher.match("unmute").intent, AssistantIntent.UNMUTE)

    def test_stop_control_and_system(self) -> None:
        """Verifies STOP_CONTROL and system operations."""
        self.assertEqual(self.matcher.match("emergency stop").intent, AssistantIntent.STOP_CONTROL)
        self.assertEqual(self.matcher.match("turn off computer").intent, AssistantIntent.SYSTEM_SHUTDOWN)

    def test_conversational_and_wake_word(self) -> None:
        """Verifies conversational input maps to CONVERSATION and wake-word maps to NONE."""
        self.assertEqual(self.matcher.match("hello").intent, AssistantIntent.CONVERSATION)
        self.assertEqual(self.matcher.match("how are you").intent, AssistantIntent.CONVERSATION)
        self.assertEqual(self.matcher.match("hey control").intent, AssistantIntent.NONE)

    def test_unknown_commands(self) -> None:
        """Verifies unknown / ambiguous commands return UNKNOWN with confidence 0.0."""
        unknown_inputs = [
            "do something interesting",
            "make my laptop smart",
            "handle this",
            "do whatever you think is best",
        ]
        for inp in unknown_inputs:
            res = self.matcher.match(inp)
            self.assertEqual(res.intent, AssistantIntent.UNKNOWN, f"Failed for unknown input: {inp}")
            self.assertEqual(res.confidence, 0.0)

    def test_safety_no_forbidden_imports(self) -> None:
        """Verifies source code of intent_matcher contains no OS execution or pyautogui imports."""
        import assistant.intent_matcher as module
        src = inspect.getsource(module)
        forbidden = ["pyautogui", "subprocess", "os.system", "eval(", "exec("]
        for term in forbidden:
            self.assertNotIn(term, src, f"Forbidden term '{term}' found in intent_matcher module!")


if __name__ == "__main__":
    unittest.main()
