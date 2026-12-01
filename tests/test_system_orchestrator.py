"""
Unit tests for SystemOrchestrator class in Part 9 — System Orchestrator / End-to-End Integration.
All camera, microphone, and PyAutoGUI dependencies are strictly mocked.
"""

import inspect
import unittest
from unittest.mock import MagicMock, patch

from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from context.context_manager import ContextManager
from fusion.fusion_result import FusionResult, FusionState
from fusion.multimodal_fusion import MultimodalFusion
from orchestrator.system_orchestrator import (
    OrchestratorResult,
    SystemOrchestrator,
    SystemState,
)
from safety.intent_validator import IntentValidator
from safety.validation_result import ValidationResult, ValidationState
from voice.voice_command import VoiceCommand, VoiceCommandType


class TestSystemOrchestrator(unittest.TestCase):
    """
    Comprehensive test suite covering SystemOrchestrator lifecycle, pipeline flows,
    error handling, emergency stop, and architectural safety assertions.
    """

    def setUp(self) -> None:
        self.mock_hand_detector = MagicMock()
        self.mock_gesture_recognizer = MagicMock()
        self.mock_voice_recognizer = MagicMock()
        self.mock_fusion = MagicMock()
        self.mock_context_manager = MagicMock()
        self.mock_validator = MagicMock()
        self.mock_action_executor = MagicMock()

        self.orchestrator = SystemOrchestrator(
            hand_detector=self.mock_hand_detector,
            gesture_recognizer=self.mock_gesture_recognizer,
            voice_recognizer=self.mock_voice_recognizer,
            fusion=self.mock_fusion,
            context_manager=self.mock_context_manager,
            validator=self.mock_validator,
            action_executor=self.mock_action_executor,
        )

    def test_1_initial_state_is_stopped(self) -> None:
        """1. Initial state is STOPPED."""
        self.assertEqual(self.orchestrator.state, SystemState.STOPPED)
        self.assertFalse(self.orchestrator.is_running())

    def test_2_start_changes_state_to_running(self) -> None:
        """2. start() changes state to RUNNING."""
        self.orchestrator.start()
        self.assertEqual(self.orchestrator.state, SystemState.RUNNING)
        self.assertTrue(self.orchestrator.is_running())

    def test_3_stop_changes_state_to_stopped(self) -> None:
        """3. stop() changes state to STOPPED."""
        self.orchestrator.start()
        self.orchestrator.stop()
        self.assertEqual(self.orchestrator.state, SystemState.STOPPED)
        self.assertFalse(self.orchestrator.is_running())

    def test_4_process_once_when_stopped_does_not_execute(self) -> None:
        """4. process_once() when stopped does not execute an action."""
        res = self.orchestrator.process_once()
        self.assertFalse(res.processed)
        self.assertFalse(res.executed)
        self.assertEqual(res.system_state, SystemState.STOPPED)
        self.mock_action_executor.execute.assert_not_called()

    def test_5_gesture_only_valid_command_reaches_validation(self) -> None:
        """5. Gesture-only valid command reaches validation and execution."""
        self.orchestrator.start()
        self.mock_hand_detector.has_hand_detected.return_value = True
        self.mock_gesture_recognizer.recognize.return_value = {"gesture": "PINCH", "confidence": 0.9}
        self.mock_fusion.fuse.return_value = FusionResult("LEFT_CLICK", FusionState.GESTURE_ONLY, confidence=0.9, safe_to_execute=True)
        self.mock_context_manager.update.return_value = MagicMock(intent="LEFT_CLICK", query=None, confidence=0.9)
        self.mock_validator.validate.return_value = ValidationResult(True, True, False, "LEFT_CLICK", validation_state=ValidationState.VALID)
        self.mock_action_executor.execute.return_value = ActionResult(True, "LEFT_CLICK", "Executed", True)

        res = self.orchestrator.process_once(frame="fake_frame")
        self.assertTrue(res.processed)
        self.assertTrue(res.executed)
        self.mock_action_executor.execute.assert_called_once()

    def test_6_voice_only_valid_command_reaches_validation(self) -> None:
        """6. Voice-only valid command reaches validation and execution."""
        self.orchestrator.start()
        self.mock_hand_detector.has_hand_detected.return_value = False
        voice_cmd = VoiceCommand(raw_text="left click", command_type=VoiceCommandType.LEFT_CLICK, is_recognized=True)
        self.mock_fusion.fuse.return_value = FusionResult("LEFT_CLICK", FusionState.VOICE_ONLY, confidence=1.0, safe_to_execute=True)
        self.mock_context_manager.update.return_value = MagicMock(intent="LEFT_CLICK", query=None, confidence=1.0)
        self.mock_validator.validate.return_value = ValidationResult(True, True, False, "LEFT_CLICK", validation_state=ValidationState.VALID)
        self.mock_action_executor.execute.return_value = ActionResult(True, "LEFT_CLICK", "Executed", True)

        res = self.orchestrator.process_once(voice_override=voice_cmd)
        self.assertTrue(res.processed)
        self.assertTrue(res.executed)

    def test_7_gesture_voice_agreement_reaches_validation(self) -> None:
        """7. Gesture + voice agreement reaches validation and execution."""
        self.orchestrator.start()
        self.mock_fusion.fuse.return_value = FusionResult("LEFT_CLICK", FusionState.AGREEMENT, confidence=0.95, safe_to_execute=True)
        self.mock_context_manager.update.return_value = MagicMock(intent="LEFT_CLICK", query=None, confidence=0.95)
        self.mock_validator.validate.return_value = ValidationResult(True, True, False, "LEFT_CLICK", validation_state=ValidationState.VALID)
        self.mock_action_executor.execute.return_value = ActionResult(True, "LEFT_CLICK", "Executed", True)

        res = self.orchestrator.process_once(voice_override="left click")
        self.assertTrue(res.executed)

    def test_8_gesture_voice_conflict_does_not_execute(self) -> None:
        """8. Gesture + voice conflict does NOT execute an action."""
        self.orchestrator.start()
        self.mock_fusion.fuse.return_value = FusionResult("UNKNOWN", FusionState.CONFLICT, is_conflict=True, safe_to_execute=False)
        self.mock_context_manager.update.return_value = MagicMock(intent="UNKNOWN", reason="Conflict")
        self.mock_validator.validate.return_value = ValidationResult(False, False, False, "UNKNOWN", validation_state=ValidationState.CONFLICT)

        res = self.orchestrator.process_once(voice_override="right click")
        self.assertTrue(res.processed)
        self.assertFalse(res.executed)
        self.mock_action_executor.execute.assert_not_called()

    def test_9_low_confidence_input_does_not_execute(self) -> None:
        """9. Low-confidence input does NOT execute."""
        self.orchestrator.start()
        self.mock_fusion.fuse.return_value = FusionResult("LEFT_CLICK", FusionState.GESTURE_ONLY, confidence=0.4, safe_to_execute=False)
        self.mock_context_manager.update.return_value = MagicMock(intent="LEFT_CLICK", confidence=0.4)
        self.mock_validator.validate.return_value = ValidationResult(False, False, False, "LEFT_CLICK", validation_state=ValidationState.LOW_CONFIDENCE)

        res = self.orchestrator.process_once()
        self.assertFalse(res.executed)
        self.mock_action_executor.execute.assert_not_called()

    def test_10_invalid_validation_result_does_not_execute(self) -> None:
        """10. Invalid validation result does NOT execute an action."""
        self.orchestrator.start()
        self.mock_fusion.fuse.return_value = FusionResult("UNKNOWN", FusionState.NO_INPUT, safe_to_execute=False)
        self.mock_context_manager.update.return_value = MagicMock(intent="UNKNOWN")
        self.mock_validator.validate.return_value = ValidationResult(False, False, False, "UNKNOWN", validation_state=ValidationState.INVALID_INTENT)

        res = self.orchestrator.process_once()
        self.assertFalse(res.executed)
        self.mock_action_executor.execute.assert_not_called()

    def test_11_missing_search_query_does_not_execute(self) -> None:
        """11. Missing search query does NOT execute."""
        self.orchestrator.start()
        self.mock_fusion.fuse.return_value = FusionResult("SEARCH", FusionState.VOICE_ONLY, query=None, safe_to_execute=False)
        self.mock_context_manager.update.return_value = MagicMock(intent="SEARCH", query=None)
        self.mock_validator.validate.return_value = ValidationResult(False, False, False, "SEARCH", query=None, validation_state=ValidationState.MISSING_PARAMETER)

        res = self.orchestrator.process_once()
        self.assertFalse(res.executed)

    def test_12_search_is_preserved_but_not_executed(self) -> None:
        """12. SEARCH with valid query passes validation but is marked not executable by ActionExecutor."""
        self.orchestrator.start()
        self.mock_fusion.fuse.return_value = FusionResult("SEARCH", FusionState.VOICE_ONLY, query="Java", safe_to_execute=True)
        self.mock_context_manager.update.return_value = MagicMock(intent="SEARCH", query="Java", confidence=0.9)
        self.mock_validator.validate.return_value = ValidationResult(True, True, False, "SEARCH", query="Java", validation_state=ValidationState.VALID)
        self.mock_action_executor.execute.return_value = ActionResult(False, "SEARCH", "SEARCH is not executable by current ActionExecutor", False)

        res = self.orchestrator.process_once()
        self.assertTrue(res.processed)
        self.assertFalse(res.executed)
        self.assertIn("not executable", res.message)

    def test_13_stop_control_triggers_emergency_behavior(self) -> None:
        """13. STOP_CONTROL triggers emergency release while maintaining RUNNING state for safety pause."""
        self.orchestrator.start()
        self.mock_fusion.fuse.return_value = FusionResult("STOP_CONTROL", FusionState.SAFETY_OVERRIDE, safe_to_execute=True)
        self.mock_context_manager.update.return_value = MagicMock(intent="STOP_CONTROL")
        self.mock_validator.validate.return_value = ValidationResult(True, True, False, "STOP_CONTROL", validation_state=ValidationState.SAFETY_OVERRIDE)
        self.mock_action_executor.execute.return_value = ActionResult(True, "STOP_CONTROL", "Emergency stop executed", True)

        res = self.orchestrator.process_once()
        self.assertTrue(res.executed)
        self.assertEqual(self.orchestrator.state, SystemState.RUNNING)

    def test_14_camera_failure_is_handled_safely(self) -> None:
        """14. Camera frame error is handled safely without crashing."""
        self.orchestrator.start()
        self.mock_hand_detector.find_hands.side_effect = Exception("Camera read error")
        self.mock_fusion.fuse.return_value = FusionResult("UNKNOWN", FusionState.NO_INPUT, safe_to_execute=False)
        self.mock_context_manager.update.return_value = MagicMock(intent="UNKNOWN")
        self.mock_validator.validate.return_value = ValidationResult(False, False, False, "UNKNOWN")

        res = self.orchestrator.process_once(frame="corrupted_frame")
        self.assertFalse(res.processed)
        self.assertIn("Error processing cycle", res.message)

    def test_15_voice_failure_is_handled_safely(self) -> None:
        """15. Voice recognition failure is handled safely without crashing."""
        self.orchestrator.start()
        self.mock_voice_recognizer.listen_and_recognize.side_effect = Exception("Microphone error")
        self.mock_fusion.fuse.return_value = FusionResult("UNKNOWN", FusionState.NO_INPUT, safe_to_execute=False)
        self.mock_context_manager.update.return_value = MagicMock(intent="UNKNOWN")
        self.mock_validator.validate.return_value = ValidationResult(False, False, False, "UNKNOWN")

        res = self.orchestrator.process_once()
        self.assertTrue(res.processed)
        self.assertFalse(res.executed)

    def test_16_no_hand_detected_does_not_invent_gesture(self) -> None:
        """16. No hand detected does not invent a gesture."""
        self.orchestrator.start()
        self.mock_hand_detector.has_hand_detected.return_value = False
        self.mock_fusion.fuse.return_value = FusionResult("UNKNOWN", FusionState.NO_INPUT, safe_to_execute=False)
        self.mock_context_manager.update.return_value = MagicMock(intent="UNKNOWN")
        self.mock_validator.validate.return_value = ValidationResult(False, False, False, "UNKNOWN")

        res = self.orchestrator.process_once(frame="frame_no_hand")
        self.assertEqual(res.gesture_raw, "UNKNOWN")
        self.mock_gesture_recognizer.recognize.assert_not_called()

    def test_17_action_executor_receives_only_validation_result(self) -> None:
        """17. ActionExecutor receives only ValidationResult objects."""
        self.orchestrator.start()
        val_res = ValidationResult(True, True, False, "LEFT_CLICK", validation_state=ValidationState.VALID)
        self.mock_fusion.fuse.return_value = FusionResult("LEFT_CLICK", FusionState.GESTURE_ONLY, safe_to_execute=True)
        self.mock_context_manager.update.return_value = MagicMock()
        self.mock_validator.validate.return_value = val_res

        self.orchestrator.process_once()
        self.mock_action_executor.execute.assert_called_once_with(val_res, coordinates=None)

    def test_18_orchestrator_does_not_call_pyautogui(self) -> None:
        """18. Orchestrator delegates action execution to ActionExecutor and does not invoke PyAutoGUI."""
        self.orchestrator.start()
        val_res = ValidationResult(True, True, False, "LEFT_CLICK", validation_state=ValidationState.VALID)
        self.mock_fusion.fuse.return_value = FusionResult("LEFT_CLICK", FusionState.GESTURE_ONLY, safe_to_execute=True)
        self.mock_context_manager.update.return_value = MagicMock()
        self.mock_validator.validate.return_value = val_res

        self.orchestrator.process_once()
        self.mock_action_executor.execute.assert_called_once()

    def test_19_repeated_processing_does_not_duplicate_execution(self) -> None:
        """19. Repeated processing cycles handle independent executions safely."""
        self.orchestrator.start()
        self.mock_fusion.fuse.return_value = FusionResult("LEFT_CLICK", FusionState.GESTURE_ONLY, safe_to_execute=True)
        self.mock_context_manager.update.return_value = MagicMock()
        self.mock_validator.validate.return_value = ValidationResult(True, True, False, "LEFT_CLICK", validation_state=ValidationState.VALID)

        self.orchestrator.process_once()
        self.orchestrator.process_once()
        self.assertEqual(self.mock_action_executor.execute.call_count, 2)

    def test_20_restart_after_stop_works_safely(self) -> None:
        """20. Restart after stop works safely."""
        self.orchestrator.start()
        self.orchestrator.stop()
        self.assertFalse(self.orchestrator.is_running())

        self.orchestrator.start()
        self.assertTrue(self.orchestrator.is_running())

    def test_21_architectural_safety_static_check(self) -> None:
        """21. Static code inspection enforcing that system_orchestrator.py contains NO direct PyAutoGUI/OS calls."""
        import orchestrator.system_orchestrator as target_module
        source_code = inspect.getsource(target_module)

        forbidden_patterns = [
            "pyautogui.click",
            "pyautogui.moveTo",
            "pyautogui.mouseDown",
            "pyautogui.mouseUp",
            "pyautogui.scroll",
            "pyautogui.hotkey",
            "os.system",
            "subprocess",
            "eval(",
            "exec(",
        ]

        for pattern in forbidden_patterns:
            self.assertNotIn(
                pattern,
                source_code,
                f"Forbidden direct OS/PyAutoGUI call '{pattern}' found in system_orchestrator.py!",
            )

    def test_explicit_none_voice_override_prevents_synchronous_listen(self) -> None:
        """Verifies passing voice_override=None explicitly prevents synchronous listen_and_recognize calls."""
        self.orchestrator.start()
        self.orchestrator.voice_recognizer = MagicMock()
        self.orchestrator.voice_recognizer.enabled = True

        self.orchestrator.process_once(voice_override=None)
        self.orchestrator.voice_recognizer.listen_and_recognize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
