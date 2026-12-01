"""
Unit tests for AssistantRequest data model class in Part 11.
"""

import unittest
from assistant.assistant_intent import AssistantIntent, RiskLevel
from assistant.assistant_request import AssistantRequest


class TestAssistantRequest(unittest.TestCase):
    """
    Test suite for AssistantRequest initialization, defaults, risk deduction, and serialization.
    """

    def test_request_initialization_defaults(self) -> None:
        """Verifies AssistantRequest default values and automatic risk deduction."""
        req = AssistantRequest(
            intent=AssistantIntent.DOWNLOAD,
            original_text="Download this file",
            normalized_text="download this file",
            target="CURRENT_ITEM",
        )

        self.assertEqual(req.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req.original_text, "Download this file")
        self.assertEqual(req.normalized_text, "download this file")
        self.assertEqual(req.language, "en")
        self.assertEqual(req.confidence, 1.0)
        self.assertEqual(req.target, "CURRENT_ITEM")
        self.assertEqual(req.risk_level, RiskLevel.LOW_RISK)
        self.assertFalse(req.requires_confirmation)
        self.assertTrue(req.is_safe)

    def test_high_risk_request_deduction(self) -> None:
        """Verifies high risk intent automatically sets requires_confirmation=True and is_safe=False."""
        req = AssistantRequest(
            intent=AssistantIntent.SYSTEM_SHUTDOWN,
            original_text="shutdown laptop",
            normalized_text="shutdown laptop",
        )

        self.assertEqual(req.risk_level, RiskLevel.HIGH_RISK)
        self.assertTrue(req.requires_confirmation)
        self.assertFalse(req.is_safe)

    def test_request_to_dict_serialization(self) -> None:
        """Verifies to_dict returns clean dictionary representation."""
        req = AssistantRequest(
            intent=AssistantIntent.OPEN_APPLICATION,
            original_text="Open Chrome",
            normalized_text="open chrome",
            target="Chrome",
            parameters={"application": "Chrome"},
        )
        data = req.to_dict()

        self.assertEqual(data["intent"], "OPEN_APPLICATION")
        self.assertEqual(data["target"], "Chrome")
        self.assertEqual(data["parameters"]["application"], "Chrome")
        self.assertEqual(data["risk_level"], "LOW_RISK")


if __name__ == "__main__":
    unittest.main()
