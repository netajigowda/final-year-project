"""
Unit tests for ContextState data model.
"""

import unittest
from context.context_state import ContextState


class TestContextState(unittest.TestCase):
    """
    Test suite for ContextState initialization, default values, copying, and dictionary conversion.
    """

    def test_1_initial_state(self) -> None:
        """1. Initial state safely represents no previous interaction, query, or intent."""
        state = ContextState()
        self.assertIsNone(state.last_fused_intent)
        self.assertIsNone(state.last_gesture_intent)
        self.assertIsNone(state.last_voice_intent)
        self.assertIsNone(state.last_query)
        self.assertIsNone(state.last_fusion_state)

    def test_2_default_values(self) -> None:
        """2. Default numeric values are zeroed."""
        state = ContextState()
        self.assertEqual(state.interaction_count, 0)
        self.assertEqual(state.last_confidence, 0.0)
        self.assertEqual(state.last_updated, 0.0)

    def test_3_context_copy_and_dict(self) -> None:
        """3. Copying state creates an isolated deep copy."""
        state1 = ContextState(last_fused_intent="SEARCH", last_query="Python", interaction_count=1)
        state2 = state1.copy()

        self.assertEqual(state2.last_fused_intent, "SEARCH")
        self.assertEqual(state2.last_query, "Python")

        # Mutate original, copy must remain untouched
        state1.last_query = "Java"
        self.assertEqual(state2.last_query, "Python")

        d = state2.to_dict()
        self.assertEqual(d["last_fused_intent"], "SEARCH")
        self.assertEqual(d["last_query"], "Python")


if __name__ == "__main__":
    unittest.main()
