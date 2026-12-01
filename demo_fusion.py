"""
Independent manual testing script for Part 5 Multimodal Fusion.
Demonstrates agreement, conflict resolution, single-modality handling, low confidence,
SEARCH query preservation, and STOP_CONTROL safety overrides.
"""

from fusion.fusion_result import FusionState
from fusion.multimodal_fusion import MultimodalFusion
from voice.voice_command import VoiceCommand, VoiceCommandType


def run_fusion_demo() -> None:
    fusion = MultimodalFusion()

    scenarios = [
        (
            "1. Agreement (PINCH + Voice Left Click)",
            {"gesture": "PINCH", "confidence": 0.92},
            VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text="left click"),
        ),
        (
            "2. Conflict (PINCH vs Voice Right Click)",
            {"gesture": "PINCH", "confidence": 0.90},
            VoiceCommand(VoiceCommandType.RIGHT_CLICK, raw_text="right click"),
        ),
        (
            "3. Gesture Only (V_SIGN + No Voice)",
            {"gesture": "V_SIGN", "confidence": 0.88},
            None,
        ),
        (
            "4. Voice Only (No Gesture + Voice Scroll Down)",
            None,
            VoiceCommand(VoiceCommandType.SCROLL_DOWN, raw_text="scroll down"),
        ),
        (
            "5. Low-Confidence Gesture + Valid Voice",
            {"gesture": "PINCH", "confidence": 0.40},
            VoiceCommand(VoiceCommandType.RIGHT_CLICK, raw_text="right click"),
        ),
        (
            "6. Voice Search Query Preservation",
            None,
            VoiceCommand(
                VoiceCommandType.SEARCH,
                raw_text="search for quantum computing",
                query="quantum computing",
            ),
        ),
        (
            "7. Safety Override (PINCH + Voice Stop Control)",
            {"gesture": "PINCH", "confidence": 0.95},
            VoiceCommand(VoiceCommandType.STOP_CONTROL, raw_text="stop control"),
        ),
        (
            "8. No Input (Unknown Gesture + No Voice)",
            {"gesture": "UNKNOWN", "confidence": 0.0},
            None,
        ),
    ]

    print("\n=== MULTIMODAL FUSION DEMO ===")
    for title, g_in, v_in in scenarios:
        res = fusion.fuse(g_in, v_in)
        print(f"\nScenario: {title}")
        print(f" -> State: {res.state.value}")
        print(f" -> Fused Intent: {res.fused_intent}")
        print(f" -> Query: {res.query}")
        print(f" -> Safe to Execute: {res.safe_to_execute}")
        print(f" -> Reason: {res.reason}")


if __name__ == "__main__":
    run_fusion_demo()
