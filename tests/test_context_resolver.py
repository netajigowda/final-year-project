"""
Unit Tests for ContextResolver in Part 14 — Context + Conversation Memory.
Tests pronoun resolution, file/download/application context, search result references,
context expiration (30s), clearing, reset, STOP_CONTROL isolation, multi-step context updates, and safety.
PURE TEST SUITE — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
import time
from assistant.assistant_core import AssistantCore
from assistant.context_resolver import ContextResolver
from assistant.conversation_memory import ConversationMemory
from assistant.assistant_intent import AssistantIntent, RiskLevel


class TestContextResolver(unittest.TestCase):
    """
    Test suite for ContextResolver pronoun/reference resolution and context lifecycle.
    """

    def setUp(self) -> None:
        self.core = AssistantCore()

    def test_1_open_chrome_then_close_it(self) -> None:
        """1. Turn 1: 'Open Chrome.' Turn 2: 'Close it.' -> reference = 'Chrome'."""
        req1 = self.core.parse_request("Open Chrome", timestamp=100.0)
        self.assertEqual(req1.intent, AssistantIntent.OPEN_APPLICATION)

        req2 = self.core.parse_request("Close it", timestamp=105.0)
        self.assertEqual(req2.intent, AssistantIntent.CLOSE_APPLICATION)
        self.assertEqual(req2.target, "CURRENT_APPLICATION")
        self.assertEqual(req2.resolved_reference, "Chrome")
        self.assertFalse(req2.requires_clarification)

    def test_2_open_project_pdf_then_rename_it(self) -> None:
        """2. Turn 1: 'Open project.pdf.' Turn 2: 'Rename it to final report.' -> CURRENT_FILE = 'project.pdf'."""
        req1 = self.core.parse_request("Open project.pdf", timestamp=100.0)
        self.assertEqual(req1.intent, AssistantIntent.OPEN_FILE)

        req2 = self.core.parse_request("Rename it to final report", timestamp=105.0)
        self.assertEqual(req2.intent, AssistantIntent.RENAME_FILE)
        self.assertEqual(req2.target, "CURRENT_FILE")
        self.assertEqual(req2.resolved_reference, "project.pdf")
        self.assertEqual(req2.parameters.get("new_name"), "final report")
        self.assertFalse(req2.requires_clarification)

    def test_3_download_this_file_then_move_it(self) -> None:
        """3. Turn 1: 'Download this file.' Turn 2: 'Move it to Documents.' -> 'it' resolves to previous item."""
        req1 = self.core.parse_request("Download this file", timestamp=100.0)
        self.assertEqual(req1.intent, AssistantIntent.DOWNLOAD)

        req2 = self.core.parse_request("Move it to Documents", timestamp=105.0)
        self.assertEqual(req2.intent, AssistantIntent.MOVE_FILE)
        self.assertIn(req2.target, ("CURRENT_ITEM", "CURRENT_FILE"))
        self.assertEqual(req2.parameters.get("destination"), "documents")
        self.assertFalse(req2.requires_clarification)

    def test_4_search_for_java_then_open_first_result(self) -> None:
        """4. Turn 1: 'Search for Java.' Turn 2: 'Open the first result.' -> target = 'FIRST_RESULT'."""
        req1 = self.core.parse_request("Search for Java", timestamp=100.0)
        self.assertEqual(req1.intent, AssistantIntent.SEARCH)

        req2 = self.core.parse_request("Open the first result", timestamp=105.0)
        self.assertEqual(req2.target, "FIRST_RESULT")
        self.assertEqual(req2.resolved_reference, "FIRST_RESULT")
        self.assertFalse(req2.requires_clarification)

    def test_5_no_previous_context_pronoun_requires_clarification(self) -> None:
        """5. 'Move it to Documents' with no previous context -> requires_clarification = True."""
        req = self.core.parse_request("Move it to Documents", timestamp=100.0)
        self.assertTrue(req.requires_clarification)
        self.assertIsNone(req.resolved_reference)

    def test_6_expired_context_requires_clarification(self) -> None:
        """6. 'Download this file.' -> wait > 30s -> 'Move it to Documents.' -> requires_clarification = True."""
        req1 = self.core.parse_request("Download this file", timestamp=100.0)
        self.assertEqual(req1.intent, AssistantIntent.DOWNLOAD)

        # 40 seconds later (simulated timestamp 140.0)
        req2 = self.core.parse_request("Move it to Documents", timestamp=140.0)
        self.assertTrue(req2.requires_clarification)

    def test_7_history_overflow_in_memory(self) -> None:
        """7. Overflow max_history limit (e.g. 25 turns) -> oldest evicted."""
        core_small = AssistantCore(max_history=5)
        for i in range(1, 10):
            core_small.parse_request(f"search query {i}", timestamp=100.0 + i)
        self.assertEqual(core_small.memory.size(), 5)

    def test_8_context_clearing(self) -> None:
        """8. clear_context() clears active context while preserving history."""
        self.core.parse_request("Open Chrome", timestamp=100.0)
        self.assertGreater(self.core.memory.size(), 0)
        self.core.clear_context()
        self.assertEqual(len(self.core.resolver.get_symbolic_context()), 0)
        self.assertEqual(self.core.memory.size(), 1)

    def test_9_reset(self) -> None:
        """9. reset() clears both active context and conversation memory."""
        self.core.parse_request("Open Chrome", timestamp=100.0)
        self.core.reset()
        self.assertEqual(len(self.core.resolver.get_symbolic_context()), 0)
        self.assertEqual(self.core.memory.size(), 0)

    def test_10_stop_control_does_not_destroy_history(self) -> None:
        """10. 'stop control' intent does NOT destroy conversation memory history."""
        self.core.parse_request("Open Chrome", timestamp=100.0)
        req_stop = self.core.parse_request("stop control", timestamp=105.0)
        self.assertEqual(req_stop.intent, AssistantIntent.STOP_CONTROL)
        self.assertGreaterEqual(self.core.memory.size(), 2)

    def test_11_multilingual_canonical_compatibility(self) -> None:
        """11. Multilingual canonical text output from Part 12 preserves context resolution."""
        # Simulated Part 12 output for Telugu "దీన్ని డౌన్లోడ్ చేయి" -> "download this"
        req1 = self.core.parse_request("download this", language="te", timestamp=100.0)
        self.assertEqual(req1.intent, AssistantIntent.DOWNLOAD)

        # Simulated Part 12 output for Telugu "ఇది Documents లో పెట్టు" -> "move it to documents"
        req2 = self.core.parse_request("move it to documents", language="te", timestamp=105.0)
        self.assertEqual(req2.intent, AssistantIntent.MOVE_FILE)
        self.assertFalse(req2.requires_clarification)

    def test_12_multi_step_context_updates(self) -> None:
        """12. Multi-step request updates context items for each sub-clause."""
        req_multi = self.core.parse_request("Open Chrome and search for Java", timestamp=100.0)
        self.assertTrue(req_multi.is_multi_step)
        sym_ctx = self.core.resolver.get_symbolic_context()
        self.assertIn("CURRENT_APPLICATION", sym_ctx)
        self.assertEqual(sym_ctx["CURRENT_APPLICATION"]["value"], "Chrome")
        self.assertIn("PREVIOUS_RESULT", sym_ctx)
        self.assertEqual(sym_ctx["PREVIOUS_RESULT"]["value"].lower(), "java")

    def test_safety_no_forbidden_imports(self) -> None:
        """Verifies source code of context_resolver contains no OS execution or pyautogui imports."""
        import assistant.context_resolver as module
        src = inspect.getsource(module)
        forbidden = ["pyautogui", "subprocess", "os.system", "eval(", "exec("]
        for term in forbidden:
            self.assertNotIn(term, src, f"Forbidden term '{term}' found in context_resolver module!")


if __name__ == "__main__":
    unittest.main()
