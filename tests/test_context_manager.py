"""
Unit tests for ContextManager class.
Verifies context state updates, search query preservation, context expiration,
safety overrides, conflict handling, and instance isolation without OS actions.
"""

import time
import unittest
from context.context_manager import ContextManager
from fusion.fusion_result import FusionResult, FusionState


class TestContextManager(unittest.TestCase):
    """
    Test suite covering ContextManager rules, query preservation, timeouts, and state isolation.
    """

    def setUp(self) -> None:
        self.cm = ContextManager()

    def test_3_context_reset(self) -> None:
        """3. Context reset clears state back to initial empty state."""
        fr = FusionResult("LEFT_CLICK", FusionState.AGREEMENT, confidence=0.9, safe_to_execute=True)
        self.cm.update(fr, timestamp=100.0)
        self.assertEqual(self.cm.get_context().interaction_count, 1)

        self.cm.reset()
        ctx = self.cm.get_context()
        self.assertEqual(ctx.interaction_count, 0)
        self.assertIsNone(ctx.last_fused_intent)

    def test_4_update_with_normal_fusion_result(self) -> None:
        """4. Update with normal FusionResult."""
        fr = FusionResult("SCROLL_DOWN", FusionState.VOICE_ONLY, confidence=1.0, safe_to_execute=True)
        res = self.cm.update(fr, timestamp=100.0)

        self.assertEqual(res.intent, "SCROLL_DOWN")
        self.assertFalse(res.used_context)
        self.assertTrue(res.safe_to_execute)

    def test_5_to_8_store_intents_and_confidence(self) -> None:
        """5-8. Stores gesture intent, voice intent, fused intent, and confidence."""
        fr = FusionResult(
            fused_intent="LEFT_CLICK",
            state=FusionState.AGREEMENT,
            confidence=0.88,
            gesture_intent="LEFT_CLICK",
            voice_intent="LEFT_CLICK",
            safe_to_execute=True,
        )
        self.cm.update(fr, timestamp=100.0)

        ctx = self.cm.get_context()
        self.assertEqual(ctx.last_fused_intent, "LEFT_CLICK")
        self.assertEqual(ctx.last_gesture_intent, "LEFT_CLICK")
        self.assertEqual(ctx.last_voice_intent, "LEFT_CLICK")
        self.assertEqual(ctx.last_confidence, 0.88)

    def test_9_to_11_query_count_and_timestamp_updates(self) -> None:
        """9-11. Stores query, increments interaction count, and updates timestamp."""
        fr = FusionResult(
            fused_intent="SEARCH",
            state=FusionState.VOICE_ONLY,
            confidence=1.0,
            query="Python tutorials",
            safe_to_execute=True,
        )
        self.cm.update(fr, timestamp=105.0)

        ctx = self.cm.get_context()
        self.assertEqual(ctx.last_query, "Python tutorials")
        self.assertEqual(ctx.interaction_count, 1)
        self.assertEqual(ctx.last_updated, 105.0)

    def test_12_search_query_stored(self) -> None:
        """12. Search query is stored in context."""
        fr = FusionResult("SEARCH", FusionState.VOICE_ONLY, query="Java tutorials", safe_to_execute=True)
        self.cm.update(fr, timestamp=100.0)

        ctx = self.cm.get_context()
        self.assertEqual(ctx.last_query, "Java tutorials")

    def test_13_previous_search_query_preserved_when_new_has_no_query(self) -> None:
        """13. Previous search query preserved when new SEARCH has no query."""
        fr1 = FusionResult("SEARCH", FusionState.VOICE_ONLY, query="Java tutorials", safe_to_execute=True)
        self.cm.update(fr1, timestamp=100.0)

        fr2 = FusionResult("SEARCH", FusionState.VOICE_ONLY, query=None, safe_to_execute=True)
        res2 = self.cm.update(fr2, timestamp=110.0)

        self.assertEqual(res2.intent, "SEARCH")
        self.assertEqual(res2.query, "Java tutorials")
        self.assertTrue(res2.used_context)
        self.assertIn("Preserved", res2.reason)

    def test_14_missing_previous_query_remains_none(self) -> None:
        """14. Missing previous query remains None when new SEARCH has no query."""
        fr = FusionResult("SEARCH", FusionState.VOICE_ONLY, query=None, safe_to_execute=True)
        res = self.cm.update(fr, timestamp=100.0)

        self.assertEqual(res.intent, "SEARCH")
        self.assertIsNone(res.query)
        self.assertFalse(res.used_context)

    def test_15_to_17_context_expiration_and_timeout(self) -> None:
        """15-17. Context usage and context timeout expiration."""
        fr1 = FusionResult("SEARCH", FusionState.VOICE_ONLY, query="Java tutorials", safe_to_execute=True)
        self.cm.update(fr1, timestamp=100.0)

        # Update at 145.0s (45 seconds later > 30s timeout)
        fr2 = FusionResult("SEARCH", FusionState.VOICE_ONLY, query=None, safe_to_execute=True)
        res2 = self.cm.update(fr2, timestamp=145.0)

        # Expired context must NOT preserve old query
        self.assertIsNone(res2.query)
        self.assertFalse(res2.used_context)

    def test_18_conflict_remains_unresolved(self) -> None:
        """18. CONFLICT remains unresolved."""
        fr = FusionResult("UNKNOWN", FusionState.CONFLICT, is_conflict=True, safe_to_execute=False)
        res = self.cm.update(fr, timestamp=100.0)

        self.assertEqual(res.intent, "UNKNOWN")
        self.assertFalse(res.safe_to_execute)
        self.assertFalse(res.used_context)

    def test_19_safety_override_is_preserved(self) -> None:
        """19. SAFETY_OVERRIDE is preserved."""
        fr = FusionResult("STOP_CONTROL", FusionState.SAFETY_OVERRIDE, safe_to_execute=True)
        res = self.cm.update(fr, timestamp=100.0)

        self.assertEqual(res.intent, "STOP_CONTROL")
        self.assertTrue(res.safe_to_execute)
        self.assertIn("Safety override", res.reason)

    def test_20_no_input_does_not_create_fake_intent(self) -> None:
        """20. NO_INPUT does not create a fake intent."""
        fr = FusionResult("UNKNOWN", FusionState.NO_INPUT, safe_to_execute=False)
        res = self.cm.update(fr, timestamp=100.0)

        self.assertEqual(res.intent, "UNKNOWN")
        self.assertFalse(res.safe_to_execute)
        self.assertFalse(res.used_context)

    def test_21_instance_isolation(self) -> None:
        """21. ContextManager instances do not share mutable state."""
        cm1 = ContextManager()
        cm2 = ContextManager()

        fr = FusionResult("SEARCH", FusionState.VOICE_ONLY, query="Isolated Query", safe_to_execute=True)
        cm1.update(fr, timestamp=100.0)

        self.assertEqual(cm1.get_context().last_query, "Isolated Query")
        self.assertIsNone(cm2.get_context().last_query)

    def test_context_expiration_resets_last_updated(self) -> None:
        """Verifies that expired context resets last_updated timestamp to prevent repetitive logging."""
        fr1 = FusionResult("SEARCH", FusionState.VOICE_ONLY, query="Test Query", safe_to_execute=True)
        self.cm.update(fr1, timestamp=100.0)

        fr2 = FusionResult("UNKNOWN", FusionState.NO_INPUT, safe_to_execute=False)
        self.cm.update(fr2, timestamp=135.0)

        self.assertEqual(self.cm.get_context().last_updated, 0.0)
        self.assertIsNone(self.cm.get_context().last_query)


if __name__ == "__main__":
    unittest.main()
