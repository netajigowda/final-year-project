"""
Unit tests for AssistantIntent and RiskLevel enum definitions in Part 11.
"""

import unittest
from assistant.assistant_intent import AssistantIntent, RiskLevel, get_default_risk_level


class TestAssistantIntent(unittest.TestCase):
    """
    Test suite for AssistantIntent and RiskLevel enums and risk mapping.
    """

    def test_assistant_intent_members(self) -> None:
        """Verifies essential AssistantIntent enum members exist."""
        self.assertEqual(AssistantIntent.DOWNLOAD.value, "DOWNLOAD")
        self.assertEqual(AssistantIntent.SEARCH.value, "SEARCH")
        self.assertEqual(AssistantIntent.OPEN_APPLICATION.value, "OPEN_APPLICATION")
        self.assertEqual(AssistantIntent.DELETE_FILE.value, "DELETE_FILE")
        self.assertEqual(AssistantIntent.SYSTEM_SHUTDOWN.value, "SYSTEM_SHUTDOWN")
        self.assertEqual(AssistantIntent.UNKNOWN.value, "UNKNOWN")

    def test_risk_level_members(self) -> None:
        """Verifies RiskLevel enum values."""
        self.assertEqual(RiskLevel.SAFE.value, "SAFE")
        self.assertEqual(RiskLevel.LOW_RISK.value, "LOW_RISK")
        self.assertEqual(RiskLevel.CONFIRMATION_REQUIRED.value, "CONFIRMATION_REQUIRED")
        self.assertEqual(RiskLevel.HIGH_RISK.value, "HIGH_RISK")

    def test_default_risk_level_mapping(self) -> None:
        """Verifies intent to default risk level mappings."""
        self.assertEqual(get_default_risk_level(AssistantIntent.SCROLL_DOWN), RiskLevel.SAFE)
        self.assertEqual(get_default_risk_level(AssistantIntent.OPEN_APPLICATION), RiskLevel.LOW_RISK)
        self.assertEqual(get_default_risk_level(AssistantIntent.DELETE_FILE), RiskLevel.CONFIRMATION_REQUIRED)
        self.assertEqual(get_default_risk_level(AssistantIntent.SYSTEM_SHUTDOWN), RiskLevel.HIGH_RISK)


if __name__ == "__main__":
    unittest.main()
