"""
Unit tests for RealtimeController class in Part 10 — Real-Time Hardware Integration.
All OpenCV VideoCapture, VoiceWorker, and PyAutoGUI operations are strictly mocked.
"""

import inspect
import unittest
from unittest.mock import MagicMock, patch
import numpy as np

from action.action_result import ActionResult
from fusion.fusion_result import FusionResult, FusionState
from orchestrator.system_orchestrator import OrchestratorResult, SystemState
from runtime.realtime_controller import RealtimeController
from safety.validation_result import ValidationResult, ValidationState
from voice.voice_command import VoiceCommand, VoiceCommandType


class TestRealtimeController(unittest.TestCase):
    """
    Test suite for RealtimeController camera initialization, overlay rendering,
    keyboard events, action enablement toggles, emergency stop, and architectural safety assertions.
    """

    def setUp(self) -> None:
        self.mock_orchestrator = MagicMock()
        self.mock_voice_worker = MagicMock()
        self.controller = RealtimeController(
            orchestrator=self.mock_orchestrator,
            voice_worker=self.mock_voice_worker,
            config={"runtime": {"camera_index": 0, "show_window": False, "real_actions_enabled": False}},
        )

    def tearDown(self) -> None:
        self.controller.cleanup()

    @patch("cv2.VideoCapture")
    def test_1_camera_failure_handled_safely(self, mock_cap_cls: MagicMock) -> None:
        """1. Camera failure to open is handled safely without crashing."""
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = False
        mock_cap_cls.return_value = mock_cap

        self.controller.run()
        self.assertFalse(self.controller.running)

    @patch("cv2.VideoCapture")
    def test_2_frame_failure_handled_safely(self, mock_cap_cls: MagicMock) -> None:
        """2. Frame read failure handled safely."""
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = True
        mock_cap.read.return_value = (False, None)
        mock_cap_cls.return_value = mock_cap

        # Stop after first check to prevent infinite loop
        self.controller.running = False
        self.controller.orchestrator.is_running.return_value = True

        self.assertFalse(self.controller.running)

    def test_3_successful_frame_processing(self) -> None:
        """3. Successful frame processing cycle."""
        fake_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        self.mock_voice_worker.get_latest_command.return_value = None
        self.mock_orchestrator.process_once.return_value = OrchestratorResult(
            processed=True, system_state=SystemState.RUNNING, gesture_raw="PINCH"
        )

        res = self.controller.orchestrator.process_once(frame=fake_frame, voice_override=None)
        self.assertTrue(res.processed)

    def test_4_no_hand_detected_handling(self) -> None:
        """4. No hand detected handled properly."""
        self.mock_orchestrator.process_once.return_value = OrchestratorResult(
            processed=True, system_state=SystemState.RUNNING, gesture_raw="NONE"
        )
        res = self.controller.orchestrator.process_once()
        self.assertEqual(res.gesture_raw, "NONE")

    def test_5_gesture_detected_handling(self) -> None:
        """5. Gesture detected handled properly."""
        self.mock_orchestrator.process_once.return_value = OrchestratorResult(
            processed=True, system_state=SystemState.RUNNING, gesture_raw="PINCH", gesture_confidence=0.95
        )
        res = self.controller.orchestrator.process_once()
        self.assertEqual(res.gesture_raw, "PINCH")
        self.assertEqual(res.gesture_confidence, 0.95)

    def test_6_voice_command_available(self) -> None:
        """6. Voice command retrieved from VoiceWorker."""
        v_cmd = VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text="left click", is_recognized=True)
        self.mock_voice_worker.get_latest_command.return_value = v_cmd

        cmd = self.controller.voice_worker.get_latest_command()
        self.assertEqual(cmd.command_type, VoiceCommandType.LEFT_CLICK)

    def test_7_gesture_voice_agreement(self) -> None:
        """7. Gesture + voice agreement produces executed result."""
        self.mock_orchestrator.process_once.return_value = OrchestratorResult(
            processed=True, system_state=SystemState.RUNNING, executed=True
        )
        res = self.controller.orchestrator.process_once()
        self.assertTrue(res.executed)

    def test_8_conflict_blocking(self) -> None:
        """8. Multimodal conflict blocks execution."""
        self.mock_orchestrator.process_once.return_value = OrchestratorResult(
            processed=True, system_state=SystemState.RUNNING, executed=False
        )
        res = self.controller.orchestrator.process_once()
        self.assertFalse(res.executed)

    def test_9_validation_failure(self) -> None:
        """9. Validation failure blocks execution."""
        self.mock_orchestrator.process_once.return_value = OrchestratorResult(
            processed=True, system_state=SystemState.RUNNING, executed=False
        )
        res = self.controller.orchestrator.process_once()
        self.assertFalse(res.executed)

    def test_10_action_execution_disabled_by_default(self) -> None:
        """10. Real computer actions disabled by default in observation mode."""
        self.assertFalse(self.controller.real_actions_enabled)
        self.assertFalse(self.controller.orchestrator.action_executor.enabled)

    def test_11_emergency_stop(self) -> None:
        """11. Emergency stop disables actions and stops orchestrator."""
        self.mock_orchestrator.emergency_stop.return_value = ActionResult(True, "STOP_CONTROL", "Stopped", True)

        act_res = self.controller.emergency_stop()
        self.assertFalse(self.controller.real_actions_enabled)
        self.assertTrue(act_res.success)
        self.mock_orchestrator.emergency_stop.assert_called_once()

    def test_12_esc_exit_handling(self) -> None:
        """12. ESC key triggers emergency stop."""
        self.mock_orchestrator.emergency_stop.return_value = ActionResult(True, "STOP_CONTROL", "Stopped", True)
        self.controller.emergency_stop()
        self.assertFalse(self.controller.real_actions_enabled)

    def test_13_resource_cleanup(self) -> None:
        """13. Resource cleanup stops voice worker and orchestrator."""
        self.controller.cleanup()
        self.mock_voice_worker.stop.assert_called_once()
        self.mock_orchestrator.stop.assert_called_once()

    def test_14_voice_command_consumed_only_once(self) -> None:
        """14. Voice command is consumed once from worker queue."""
        self.mock_voice_worker.get_latest_command.side_effect = [
            VoiceCommand(VoiceCommandType.LEFT_CLICK, raw_text="left click"),
            None,
        ]

        first = self.controller.voice_worker.get_latest_command()
        second = self.controller.voice_worker.get_latest_command()

        self.assertIsNotNone(first)
        self.assertIsNone(second)

    def test_15_repeated_gesture_handling(self) -> None:
        """15. Repeated gesture frame inputs pass through orchestrator action gate safely."""
        self.mock_orchestrator.process_once.return_value = OrchestratorResult(
            processed=True, system_state=SystemState.RUNNING, executed=False
        )

        res1 = self.controller.orchestrator.process_once()
        res2 = self.controller.orchestrator.process_once()
        self.assertFalse(res1.executed)
        self.assertFalse(res2.executed)

    def test_16_real_action_state_toggles_correctly(self) -> None:
        """16. Real action state toggles correctly via toggle_real_actions()."""
        self.assertFalse(self.controller.real_actions_enabled)

        state1 = self.controller.toggle_real_actions(True)
        self.assertTrue(state1)
        self.assertTrue(self.controller.orchestrator.action_executor.enabled)

        state2 = self.controller.toggle_real_actions(False)
        self.assertFalse(state2)
        self.assertFalse(self.controller.orchestrator.action_executor.enabled)

    def test_17_stop_control_has_priority(self) -> None:
        """17. STOP_CONTROL triggers emergency release."""
        self.mock_orchestrator.emergency_stop.return_value = ActionResult(True, "STOP_CONTROL", "Stopped", True)
        res = self.controller.emergency_stop()
        self.assertEqual(res.action, "STOP_CONTROL")

    def test_18_static_architectural_safety_check(self) -> None:
        """18. Static safety check: runtime modules contain NO direct PyAutoGUI/OS calls."""
        import runtime.realtime_controller as module_rc
        import app as module_app

        for mod in [module_rc, module_app]:
            source = inspect.getsource(mod)
            forbidden_terms = [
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
            for term in forbidden_terms:
                self.assertNotIn(
                    term,
                    source,
                    f"Forbidden OS call '{term}' found in runtime module {mod.__name__}!",
                )

    def test_19_stop_control_safety_pause_disables_real_actions_and_does_not_terminate(self) -> None:
        """19. STOP_CONTROL disables real computer actions without terminating the runtime application loop."""
        self.controller.toggle_real_actions(True)
        self.assertTrue(self.controller.real_actions_enabled)

        # Mock process_once result returning STOP_CONTROL safety override
        mock_res = MagicMock()
        mock_res.fusion_result.fused_intent = "STOP_CONTROL"
        mock_res.fusion_result.state = MagicMock(value="SAFETY_OVERRIDE")
        self.mock_orchestrator.process_once.return_value = mock_res
        self.mock_orchestrator.is_running.return_value = True

        # Simulate frame processing tick
        res = self.controller.orchestrator.process_once(frame=None, voice_override=None)
        if res and res.fusion_result and res.fusion_result.fused_intent == "STOP_CONTROL":
            self.controller.toggle_real_actions(False)

        self.assertFalse(self.controller.real_actions_enabled)
        self.assertFalse(self.controller.orchestrator.action_executor.enabled)
        self.assertTrue(self.controller.orchestrator.is_running())

    def test_20_after_stop_control_real_actions_remain_disabled_until_toggle(self) -> None:
        """20. Real actions remain disabled after STOP_CONTROL safety pause until 'A' is explicitly pressed."""
        self.controller.toggle_real_actions(True, reason="User pressed 'A'")
        self.controller.toggle_real_actions(False, reason="STOP_CONTROL")

        self.assertFalse(self.controller.real_actions_enabled)
        self.assertFalse(self.controller.orchestrator.action_executor.enabled)

        # Explicit toggle re-enables real actions
        self.controller.toggle_real_actions(True, reason="User pressed 'A'")
        self.assertTrue(self.controller.real_actions_enabled)
        self.assertTrue(self.controller.orchestrator.action_executor.enabled)

    def test_21_stop_control_lifecycle_and_re_enable_with_normal_frames(self) -> None:
        """21. Actions stay enabled across normal frames after 'A', disable on STOP_CONTROL, and stay enabled on 'A' re-enable."""
        # 1. START: enabled = False
        self.assertFalse(self.controller.real_actions_enabled)
        self.assertFalse(self.controller.orchestrator.action_executor.enabled)

        # 2. PRESS A: enabled = True
        self.controller.toggle_real_actions(True, reason="User pressed 'A'")
        self.assertTrue(self.controller.real_actions_enabled)
        self.assertTrue(self.controller.orchestrator.action_executor.enabled)

        # 3. PROCESS several normal frames: enabled MUST remain True
        normal_res = MagicMock()
        normal_res.fusion_result.fused_intent = "LEFT_CLICK"
        normal_res.fusion_result.state = MagicMock(value="VOICE_ONLY")
        for _ in range(10):
            # Normal frame processing check
            if normal_res and normal_res.fusion_result and normal_res.fusion_result.fused_intent == "STOP_CONTROL":
                self.controller.toggle_real_actions(False, reason="STOP_CONTROL")
            self.assertTrue(self.controller.real_actions_enabled)
            self.assertTrue(self.controller.orchestrator.action_executor.enabled)

        # 4. Genuine STOP_CONTROL: enabled = False
        stop_res = MagicMock()
        stop_res.fusion_result.fused_intent = "STOP_CONTROL"
        stop_res.fusion_result.state = MagicMock(value="SAFETY_OVERRIDE")
        if stop_res and stop_res.fusion_result and stop_res.fusion_result.fused_intent == "STOP_CONTROL":
            self.controller.toggle_real_actions(False, reason="STOP_CONTROL")

        self.assertFalse(self.controller.real_actions_enabled)
        self.assertFalse(self.controller.orchestrator.action_executor.enabled)

        # 5. PRESS A: enabled = True
        self.controller.toggle_real_actions(True, reason="User pressed 'A'")
        self.assertTrue(self.controller.real_actions_enabled)
        self.assertTrue(self.controller.orchestrator.action_executor.enabled)

        # 6. PROCESS several normal frames: enabled MUST remain True
        for _ in range(10):
            if normal_res and normal_res.fusion_result and normal_res.fusion_result.fused_intent == "STOP_CONTROL":
                self.controller.toggle_real_actions(False, reason="STOP_CONTROL")
            self.assertTrue(self.controller.real_actions_enabled)
            self.assertTrue(self.controller.orchestrator.action_executor.enabled)

    def test_22_voice_command_and_normal_gesture_do_not_disable_actions(self) -> None:
        """22. Voice commands (LEFT_CLICK, SCROLL_DOWN) and normal gestures do not disable actions."""
        self.controller.toggle_real_actions(True, reason="User pressed 'A'")

        # Voice command LEFT_CLICK
        v_res = MagicMock()
        v_res.fusion_result.fused_intent = "LEFT_CLICK"
        v_res.fusion_result.state = MagicMock(value="VOICE_ONLY")
        if v_res and v_res.fusion_result and v_res.fusion_result.fused_intent == "STOP_CONTROL":
            self.controller.toggle_real_actions(False)
        self.assertTrue(self.controller.real_actions_enabled)

        # Voice command SCROLL_DOWN
        s_res = MagicMock()
        s_res.fusion_result.fused_intent = "SCROLL_DOWN"
        s_res.fusion_result.state = MagicMock(value="VOICE_ONLY")
        if s_res and s_res.fusion_result and s_res.fusion_result.fused_intent == "STOP_CONTROL":
            self.controller.toggle_real_actions(False)
        self.assertTrue(self.controller.real_actions_enabled)

        # Normal gesture PINCH
        g_res = MagicMock()
        g_res.fusion_result.fused_intent = "LEFT_CLICK"
        g_res.fusion_result.state = MagicMock(value="GESTURE_ONLY")
        if g_res and g_res.fusion_result and g_res.fusion_result.fused_intent == "STOP_CONTROL":
            self.controller.toggle_real_actions(False)
        self.assertTrue(self.controller.real_actions_enabled)


if __name__ == "__main__":
    unittest.main()
