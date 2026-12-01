"""
Unit tests for MultimodalFusion decision engine.
Verifies agreement, conflict detection, single-modality handling, low-confidence filtering,
SEARCH query preservation, and STOP_CONTROL safety overrides without invoking OS actions.
"""

import unittest
import sys
from fusion.fusion_result import FusionState
from fusion.multimodal_fusion import MultimodalFusion
from voice.voice_command import VoiceCommand, VoiceCommandType


class TestMultimodalFusion(unittest.TestCase):
    """
    Comprehensive test suite for MultimodalFusion decision logic.
    """

    def setUp(self) -> None:
        self.fusion = MultimodalFusion()

    def test_1_gesture_left_click_voice_left_click_agreement(self) -> None:
        """1. Gesture LEFT_CLICK + Voice LEFT_CLICK -> AGREEMENT."""
        g_in = {"gesture": "PINCH", "confidence": 0.90}
        v_in = VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text="left click")

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.AGREEMENT)
        self.assertEqual(res.fused_intent, "LEFT_CLICK")
        self.assertTrue(res.safe_to_execute)
        self.assertFalse(res.is_conflict)

    def test_2_gesture_right_click_voice_right_click_agreement(self) -> None:
        """2. Gesture RIGHT_CLICK + Voice RIGHT_CLICK -> AGREEMENT."""
        g_in = {"gesture": "V_SIGN", "confidence": 0.88}
        v_in = VoiceCommand(VoiceCommandType.RIGHT_CLICK, raw_text="right click")

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.AGREEMENT)
        self.assertEqual(res.fused_intent, "RIGHT_CLICK")
        self.assertTrue(res.safe_to_execute)

    def test_3_gesture_left_click_voice_right_click_conflict(self) -> None:
        """3. Gesture LEFT_CLICK + Voice RIGHT_CLICK -> CONFLICT."""
        g_in = {"gesture": "PINCH", "confidence": 0.92}
        v_in = VoiceCommand(VoiceCommandType.RIGHT_CLICK, raw_text="right click")

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.CONFLICT)
        self.assertEqual(res.fused_intent, "UNKNOWN")
        self.assertTrue(res.is_conflict)
        self.assertFalse(res.safe_to_execute)
        self.assertIn("Conflicting", res.reason)

    def test_4_gesture_right_click_voice_left_click_conflict(self) -> None:
        """4. Gesture RIGHT_CLICK + Voice LEFT_CLICK -> CONFLICT."""
        g_in = {"gesture": "V_SIGN", "confidence": 0.85}
        v_in = VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text="left click")

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.CONFLICT)
        self.assertEqual(res.fused_intent, "UNKNOWN")
        self.assertTrue(res.is_conflict)
        self.assertFalse(res.safe_to_execute)

    def test_5_gesture_only(self) -> None:
        """5. Gesture only -> GESTURE_ONLY."""
        g_in = {"gesture": "PINCH", "confidence": 0.90}

        res = self.fusion.fuse(g_in, None)
        self.assertEqual(res.state, FusionState.GESTURE_ONLY)
        self.assertEqual(res.fused_intent, "LEFT_CLICK")
        self.assertTrue(res.safe_to_execute)

    def test_6_voice_only(self) -> None:
        """6. Voice only -> VOICE_ONLY."""
        v_in = VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text="left click")

        res = self.fusion.fuse(None, v_in)
        self.assertEqual(res.state, FusionState.VOICE_ONLY)
        self.assertEqual(res.fused_intent, "LEFT_CLICK")
        self.assertTrue(res.safe_to_execute)

    def test_7_no_input(self) -> None:
        """7. No input -> NO_INPUT."""
        res = self.fusion.fuse(None, None)
        self.assertEqual(res.state, FusionState.NO_INPUT)
        self.assertEqual(res.fused_intent, "UNKNOWN")
        self.assertFalse(res.safe_to_execute)

    def test_8_gesture_unknown_voice_valid(self) -> None:
        """8. Gesture UNKNOWN + Voice LEFT_CLICK -> VOICE_ONLY."""
        g_in = {"gesture": "UNKNOWN", "confidence": 0.0}
        v_in = VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text="left click")

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.VOICE_ONLY)
        self.assertEqual(res.fused_intent, "LEFT_CLICK")
        self.assertTrue(res.safe_to_execute)

    def test_9_gesture_valid_voice_unknown(self) -> None:
        """9. Gesture LEFT_CLICK + Voice UNKNOWN -> GESTURE_ONLY."""
        g_in = {"gesture": "PINCH", "confidence": 0.90}
        v_in = VoiceCommand(VoiceCommandType.UNKNOWN, is_recognized=False)

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.GESTURE_ONLY)
        self.assertEqual(res.fused_intent, "LEFT_CLICK")
        self.assertTrue(res.safe_to_execute)

    def test_10_low_confidence_gesture_with_valid_voice(self) -> None:
        """10. Low-confidence gesture + valid voice -> Voice intent prioritized over low-conf gesture."""
        g_in = {"gesture": "PINCH", "confidence": 0.40} # < 0.70 threshold
        v_in = VoiceCommand(VoiceCommandType.RIGHT_CLICK, raw_text="right click")

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.VOICE_ONLY)
        self.assertEqual(res.fused_intent, "RIGHT_CLICK")
        self.assertTrue(res.safe_to_execute)

    def test_11_voice_search_preserves_query(self) -> None:
        """11. Voice SEARCH + query -> SEARCH with query preserved."""
        v_in = VoiceCommand(
            VoiceCommandType.SEARCH, raw_text="search for python tutorials", query="python tutorials"
        )

        res = self.fusion.fuse(None, v_in)
        self.assertEqual(res.state, FusionState.VOICE_ONLY)
        self.assertEqual(res.fused_intent, "SEARCH")
        self.assertEqual(res.query, "python tutorials")
        self.assertTrue(res.safe_to_execute)

    def test_12_stop_control_safety_override(self) -> None:
        """12. Voice STOP_CONTROL + normal gesture -> SAFETY_OVERRIDE."""
        g_in = {"gesture": "PINCH", "confidence": 0.90}
        v_in = VoiceCommand(VoiceCommandType.STOP_CONTROL, raw_text="stop control")

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.SAFETY_OVERRIDE)
        self.assertEqual(res.fused_intent, "STOP_CONTROL")
        self.assertTrue(res.safe_to_execute)

    def test_13_both_unknown_returns_no_input(self) -> None:
        """13. Both UNKNOWN -> NO_INPUT / UNKNOWN."""
        g_in = {"gesture": "UNKNOWN", "confidence": 0.0}
        v_in = VoiceCommand(VoiceCommandType.UNKNOWN, is_recognized=False)

        res = self.fusion.fuse(g_in, v_in)
        self.assertEqual(res.state, FusionState.NO_INPUT)
        self.assertEqual(res.fused_intent, "UNKNOWN")

    def test_14_no_arbitrary_os_action_imports(self) -> None:
        """14. Confirms fusion module does not import OS execution libraries."""
        import fusion.multimodal_fusion as mf_module

        module_dict = sys.modules
        self.assertNotIn("pyautogui", getattr(mf_module, "__dict__", {}))

    def test_15_explanation_reason_string(self) -> None:
        """15. Fused result contains explanatory reason string."""
        res = self.fusion.fuse({"gesture": "PINCH", "confidence": 0.9}, None)
        self.assertIsNotNone(res.reason)
        self.assertGreater(len(res.reason), 0)

    def test_16_confidence_calculation(self) -> None:
        """16. Confidence is transparently derived from gesture input."""
        res = self.fusion.fuse({"gesture": "PINCH", "confidence": 0.88}, None)
        self.assertEqual(res.confidence, 0.88)


if __name__ == "__main__":
    unittest.main()
