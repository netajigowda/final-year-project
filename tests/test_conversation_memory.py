"""
Unit Tests for ConversationMemory in Part 14 — Context + Conversation Memory.
Tests bounded history buffer, turn counter, retrieval methods, privacy sanitization,
history clearing, and safety constraints without executing OS actions.
PURE TEST SUITE — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
import time
from assistant.conversation_memory import ConversationMemory, ConversationTurn
from assistant.assistant_request import AssistantRequest
from assistant.assistant_intent import AssistantIntent, RiskLevel


class TestConversationMemory(unittest.TestCase):
    """
    Test suite for ConversationMemory bounded history buffer and privacy protection.
    """

    def setUp(self) -> None:
        self.memory = ConversationMemory(max_history=20)

    def test_add_and_retrieve_turn(self) -> None:
        """Verifies adding turn to memory and retrieving fields."""
        req = AssistantRequest(
            intent=AssistantIntent.OPEN_APPLICATION,
            original_text="open Chrome",
            normalized_text="open chrome",
            target="Chrome",
            parameters={"application": "Chrome"},
            confidence=0.95,
            risk_level=RiskLevel.LOW_RISK,
        )
        turn = self.memory.add_turn(req, success=True)
        self.assertEqual(turn.turn_id, 1)
        self.assertEqual(turn.intent, AssistantIntent.OPEN_APPLICATION)
        self.assertEqual(turn.target, "Chrome")
        self.assertTrue(turn.success)
        self.assertEqual(self.memory.size(), 1)

    def test_bounded_history_overflow(self) -> None:
        """Verifies that adding more turns than max_history evicts the oldest turns."""
        mem = ConversationMemory(max_history=5)
        for i in range(1, 10):
            req = AssistantRequest(
                intent=AssistantIntent.SEARCH,
                original_text=f"search query {i}",
                normalized_text=f"search query {i}",
                parameters={"query": f"query {i}"},
            )
            mem.add_turn(req)

        self.assertEqual(mem.size(), 5)
        history = mem.get_history()
        # Oldest turns 1-4 should be evicted; turns 5-9 remain
        self.assertEqual(history[0].original_text, "search query 5")
        self.assertEqual(history[-1].original_text, "search query 9")

    def test_get_last_turn_and_last_intent(self) -> None:
        """Verifies retrieval of last turn and last turn with specific intent."""
        req1 = self.memory.add_turn(
            AssistantRequest(
                intent=AssistantIntent.OPEN_APPLICATION,
                original_text="open chrome",
                normalized_text="open chrome",
                target="Chrome",
            )
        )
        req2 = self.memory.add_turn(
            AssistantRequest(
                intent=AssistantIntent.SEARCH,
                original_text="search for python",
                normalized_text="search for python",
                parameters={"query": "python"},
            )
        )

        last_turn = self.memory.get_last_turn()
        self.assertEqual(last_turn.intent, AssistantIntent.SEARCH)

        last_app_turn = self.memory.get_last_turn_with_intent(AssistantIntent.OPEN_APPLICATION)
        self.assertEqual(last_app_turn.target, "Chrome")

    def test_privacy_sanitization(self) -> None:
        """Verifies that sensitive password/token patterns are redacted in memory."""
        raw_sensitive = "open site password=mySecret123"
        sanitized = ConversationMemory.sanitize_text(raw_sensitive)
        self.assertNotIn("mySecret123", sanitized)
        self.assertIn("[REDACTED]", sanitized)

    def test_clear_history(self) -> None:
        """Verifies clearing history empties memory."""
        req = AssistantRequest(intent=AssistantIntent.CLICK, original_text="click", normalized_text="click")
        self.memory.add_turn(req)
        self.assertEqual(self.memory.size(), 1)
        self.memory.clear_history()
        self.assertEqual(self.memory.size(), 0)

    def test_safety_no_forbidden_imports(self) -> None:
        """Verifies source code of conversation_memory contains no OS execution or pyautogui imports."""
        import assistant.conversation_memory as module
        src = inspect.getsource(module)
        forbidden = ["pyautogui", "subprocess", "os.system", "eval(", "exec("]
        for term in forbidden:
            self.assertNotIn(term, src, f"Forbidden term '{term}' found in conversation_memory module!")


if __name__ == "__main__":
    unittest.main()
