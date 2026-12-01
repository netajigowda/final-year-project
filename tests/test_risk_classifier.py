"""
Unit Tests for RiskClassifier in Part 13 — Natural Language Intent Understanding.
Verifies four-tier risk classification: SAFE, LOW_RISK, CONFIRMATION_REQUIRED, HIGH_RISK,
confirmation requirement rules, and safety verification logic.
PURE TEST SUITE — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
from assistant.risk_classifier import RiskClassifier
from assistant.assistant_intent import AssistantIntent, RiskLevel


class TestRiskClassifier(unittest.TestCase):
    """
    Test suite for RiskClassifier safety risk evaluation.
    """

    def setUp(self) -> None:
        self.classifier = RiskClassifier()

    def test_safe_intent_classification(self) -> None:
        """Verifies SAFE risk level classification for read/scroll/search/volume/media/conversation."""
        safe_intents = [
            AssistantIntent.CONVERSATION,
            AssistantIntent.NONE,
            AssistantIntent.SEARCH,
            AssistantIntent.SCROLL_DOWN,
            AssistantIntent.SCROLL_UP,
            AssistantIntent.VOLUME_UP,
            AssistantIntent.VOLUME_DOWN,
            AssistantIntent.PLAY_MEDIA,
            AssistantIntent.PAUSE_MEDIA,
        ]
        for intent in safe_intents:
            risk = self.classifier.classify(intent)
            self.assertEqual(risk, RiskLevel.SAFE, f"Failed for intent: {intent}")

    def test_low_risk_intent_classification(self) -> None:
        """Verifies LOW_RISK classification for click/copy/paste/open app/refresh/screenshot."""
        low_risk_intents = [
            AssistantIntent.CLICK,
            AssistantIntent.COPY_TEXT,
            AssistantIntent.PASTE_TEXT,
            AssistantIntent.OPEN_APPLICATION,
            AssistantIntent.REFRESH,
            AssistantIntent.TAKE_SCREENSHOT,
        ]
        for intent in low_risk_intents:
            risk = self.classifier.classify(intent)
            self.assertEqual(risk, RiskLevel.LOW_RISK, f"Failed for intent: {intent}")

    def test_confirmation_required_intent_classification(self) -> None:
        """Verifies CONFIRMATION_REQUIRED classification for download/move/rename/create folder/upload/close app."""
        confirm_intents = [
            AssistantIntent.DOWNLOAD,
            AssistantIntent.MOVE_FILE,
            AssistantIntent.RENAME_FILE,
            AssistantIntent.CREATE_FOLDER,
            AssistantIntent.UPLOAD,
            AssistantIntent.CLOSE_APPLICATION,
            AssistantIntent.DELETE_FILE,
            AssistantIntent.STOP_CONTROL,
        ]
        for intent in confirm_intents:
            risk = self.classifier.classify(intent)
            self.assertEqual(risk, RiskLevel.CONFIRMATION_REQUIRED, f"Failed for intent: {intent}")

    def test_high_risk_intent_classification(self) -> None:
        """Verifies HIGH_RISK classification for shutdown/restart/sleep/lock."""
        high_risk_intents = [
            AssistantIntent.SYSTEM_SHUTDOWN,
            AssistantIntent.SYSTEM_RESTART,
            AssistantIntent.SYSTEM_SLEEP,
            AssistantIntent.SYSTEM_LOCK,
        ]
        for intent in high_risk_intents:
            risk = self.classifier.classify(intent)
            self.assertEqual(risk, RiskLevel.HIGH_RISK, f"Failed for intent: {intent}")

    def test_requires_confirmation_method(self) -> None:
        """Verifies requires_confirmation logic."""
        self.assertFalse(self.classifier.requires_confirmation(RiskLevel.SAFE))
        self.assertFalse(self.classifier.requires_confirmation(RiskLevel.LOW_RISK))
        self.assertTrue(self.classifier.requires_confirmation(RiskLevel.CONFIRMATION_REQUIRED))
        self.assertTrue(self.classifier.requires_confirmation(RiskLevel.HIGH_RISK))

    def test_is_safe_method(self) -> None:
        """Verifies is_safe logic."""
        self.assertTrue(self.classifier.is_safe(RiskLevel.SAFE, AssistantIntent.SCROLL_DOWN))
        self.assertTrue(self.classifier.is_safe(RiskLevel.LOW_RISK, AssistantIntent.OPEN_APPLICATION))
        self.assertFalse(self.classifier.is_safe(RiskLevel.HIGH_RISK, AssistantIntent.SYSTEM_SHUTDOWN))
        self.assertFalse(self.classifier.is_safe(RiskLevel.SAFE, AssistantIntent.UNKNOWN))

    def test_safety_no_forbidden_imports(self) -> None:
        """Verifies source code of risk_classifier contains no OS execution or pyautogui imports."""
        import assistant.risk_classifier as module
        src = inspect.getsource(module)
        forbidden = ["pyautogui", "subprocess", "os.system", "eval(", "exec("]
        for term in forbidden:
            self.assertNotIn(term, src, f"Forbidden term '{term}' found in risk_classifier module!")


if __name__ == "__main__":
    unittest.main()
