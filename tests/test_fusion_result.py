"""
Unit tests for FusionResult data model.
"""

import unittest
from fusion.fusion_result import FusionResult, FusionState


class TestFusionResult(unittest.TestCase):
    """
    Test suite for FusionResult initialization and dictionary conversion.
    """

    def test_fusion_result_attributes(self) -> None:
        res = FusionResult(
            fused_intent="LEFT_CLICK",
            state=FusionState.AGREEMENT,
            confidence=0.95,
            gesture_intent="LEFT_CLICK",
            voice_intent="LEFT_CLICK",
            safe_to_execute=True,
            reason="Multimodal agreement on 'LEFT_CLICK'",
        )
        self.assertEqual(res.fused_intent, "LEFT_CLICK")
        self.assertEqual(res.state, FusionState.AGREEMENT)
        self.assertEqual(res.confidence, 0.95)
        self.assertTrue(res.safe_to_execute)
        self.assertFalse(res.is_conflict)

        d = res.to_dict()
        self.assertEqual(d["fused_intent"], "LEFT_CLICK")
        self.assertEqual(d["state"], "AGREEMENT")
        self.assertEqual(d["confidence"], 0.95)
        self.assertTrue(d["safe_to_execute"])


if __name__ == "__main__":
    unittest.main()
