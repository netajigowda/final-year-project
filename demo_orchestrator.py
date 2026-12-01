"""
Demo script for Part 9 — System Orchestrator / End-to-End Multimodal Integration.
Demonstrates end-to-end multimodal control pipeline across 6 key scenarios with mocked dependencies.
REAL WEBCAM, MICROPHONE, AND COMPUTER ACTIONS ARE DISABLED DURING DEMO MODE.
"""

from unittest.mock import MagicMock, patch

from action.action_result import ActionResult
from fusion.fusion_result import FusionResult, FusionState
from orchestrator.system_orchestrator import SystemOrchestrator
from safety.validation_result import ValidationResult, ValidationState
from voice.voice_command import VoiceCommand, VoiceCommandType


def main() -> None:
    """
    Demonstrate Part 9 SystemOrchestrator pipeline across 6 scenarios.
    """
    print("=" * 75)
    print("PART 9 — SYSTEM ORCHESTRATOR / END-TO-END INTEGRATION DEMO")
    print("DEMO MODE — HARDWARE & REAL COMPUTER ACTIONS SAFELY MOCKED")
    print("=" * 75)

    with patch("pyautogui.click"), patch("pyautogui.mouseUp"):

        # Mock dependencies to isolate orchestrator pipeline logic
        hand_detector = MagicMock()
        gesture_recognizer = MagicMock()
        voice_recognizer = MagicMock()
        fusion = MagicMock()
        context_manager = MagicMock()
        validator = MagicMock()
        action_executor = MagicMock()

        orchestrator = SystemOrchestrator(
            hand_detector=hand_detector,
            gesture_recognizer=gesture_recognizer,
            voice_recognizer=voice_recognizer,
            fusion=fusion,
            context_manager=context_manager,
            validator=validator,
            action_executor=action_executor,
        )

        orchestrator.start()

        scenarios = [
            (
                "Scenario 1: Gesture + Voice Agreement (LEFT_CLICK)",
                {"gesture": "PINCH", "confidence": 0.90},
                VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text="left click", is_recognized=True),
                FusionResult("LEFT_CLICK", FusionState.AGREEMENT, confidence=0.90, safe_to_execute=True),
                ValidationResult(True, True, False, "LEFT_CLICK", validation_state=ValidationState.VALID),
                ActionResult(True, "LEFT_CLICK", "Executed left click via PyAutoGUI mock", True),
            ),
            (
                "Scenario 2: Gesture + Voice Conflict (LEFT_CLICK vs RIGHT_CLICK)",
                {"gesture": "PINCH", "confidence": 0.90},
                VoiceCommand(VoiceCommandType.RIGHT_CLICK, raw_text="right click", is_recognized=True),
                FusionResult("UNKNOWN", FusionState.CONFLICT, is_conflict=True, safe_to_execute=False),
                ValidationResult(False, False, False, "UNKNOWN", validation_state=ValidationState.CONFLICT),
                ActionResult(False, "UNKNOWN", "Blocked by validation gate: Conflict", False),
            ),
            (
                "Scenario 3: Voice-Only COPY",
                {"gesture": "UNKNOWN", "confidence": 0.0},
                VoiceCommand(VoiceCommandType.COPY, raw_text="copy text", is_recognized=True),
                FusionResult("COPY", FusionState.VOICE_ONLY, confidence=0.95, safe_to_execute=True),
                ValidationResult(True, True, False, "COPY", validation_state=ValidationState.VALID),
                ActionResult(True, "COPY", "Executed Ctrl+C hotkey via PyAutoGUI mock", True),
            ),
            (
                "Scenario 4: SEARCH Command (Preserved but Not Executable)",
                {"gesture": "UNKNOWN", "confidence": 0.0},
                VoiceCommand(VoiceCommandType.SEARCH, raw_text="search Java tutorials", query="Java tutorials", is_recognized=True),
                FusionResult("SEARCH", FusionState.VOICE_ONLY, query="Java tutorials", confidence=0.90, safe_to_execute=True),
                ValidationResult(True, True, False, "SEARCH", query="Java tutorials", validation_state=ValidationState.VALID),
                ActionResult(False, "SEARCH", "SEARCH is not executable by current ActionExecutor.", False),
            ),
            (
                "Scenario 5: STOP_CONTROL (Emergency Release & Override)",
                {"gesture": "OPEN_PALM", "confidence": 0.95},
                None,
                FusionResult("STOP_CONTROL", FusionState.SAFETY_OVERRIDE, confidence=0.95, safe_to_execute=True),
                ValidationResult(True, True, False, "STOP_CONTROL", validation_state=ValidationState.SAFETY_OVERRIDE),
                ActionResult(True, "STOP_CONTROL", "Emergency stop executed: mouse buttons released", True),
            ),
            (
                "Scenario 6: Low Confidence Input",
                {"gesture": "PINCH", "confidence": 0.30},
                None,
                FusionResult("LEFT_CLICK", FusionState.GESTURE_ONLY, confidence=0.30, safe_to_execute=False),
                ValidationResult(False, False, False, "LEFT_CLICK", validation_state=ValidationState.LOW_CONFIDENCE),
                ActionResult(False, "LEFT_CLICK", "Blocked by validation gate: Low confidence", False),
            ),
        ]

        for title, gest_in, voice_in, fuse_out, val_out, act_out in scenarios:
            # Ensure orchestrator is running for each cycle except post-STOP_CONTROL
            if not orchestrator.is_running():
                orchestrator.start()

            hand_detector.has_hand_detected.return_value = gest_in["gesture"] != "UNKNOWN"
            gesture_recognizer.recognize.return_value = gest_in
            fusion.fuse.return_value = fuse_out
            context_manager.update.return_value = MagicMock(
                intent=fuse_out.fused_intent, query=fuse_out.query, confidence=fuse_out.confidence
            )
            validator.validate.return_value = val_out
            action_executor.execute.return_value = act_out

            res = orchestrator.process_once(
                frame="mock_frame", voice_override=voice_in
            )

            print(f"\n--- {title} ---")
            print(f"  [INPUT]      Gesture: {res.gesture_raw} (conf={res.gesture_confidence:.2f}) | Voice: {voice_in}")
            print(f"  [FUSION]     State: {fuse_out.state.value} | Fused Intent: {fuse_out.fused_intent}")
            print(f"  [CONTEXT]    Intent: {fuse_out.fused_intent} | Query: {fuse_out.query}")
            print(f"  [VALIDATION] State: {val_out.validation_state.value} | Valid: {val_out.is_valid}")
            print(f"  [ACTION]     Executed: {res.executed} | Message: {res.message}")
            print(f"  [FINAL]      System State: {res.system_state.value}")

    print("\n" + "=" * 75)
    print("DEMO COMPLETE — ALL PIPELINE CYCLES EXECUTED SAFELY")
    print("=" * 75)


if __name__ == "__main__":
    main()
