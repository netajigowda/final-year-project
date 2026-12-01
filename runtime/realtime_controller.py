"""
Realtime Controller runtime implementation for Part 10 — Real-Time Hardware Integration.
Connects real webcam video streaming, VoiceWorker background listener, and SystemOrchestrator
in a safe, interactive, and interruptible runtime loop with on-screen status overlay.
"""

import time
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np

from action.action_result import ActionResult
from orchestrator.system_orchestrator import SystemOrchestrator, SystemState
from runtime.voice_worker import VoiceWorker
from utils.config_loader import load_config
from utils.logger import logger


class RealtimeController:
    """
    Main runtime controller linking real camera capture and background voice worker
    to SystemOrchestrator with explicit action enable toggles and emergency stop gates.
    """

    def __init__(
        self,
        orchestrator: Optional[SystemOrchestrator] = None,
        voice_worker: Optional[VoiceWorker] = None,
        config: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize RealtimeController with configuration and component instances.
        """
        if config is None:
            full_config = load_config()
            config_runtime = full_config.get("runtime", {})
        else:
            config_runtime = config.get("runtime", {})

        self.camera_index: int = int(config_runtime.get("camera_index", 0))
        self.show_window: bool = bool(config_runtime.get("show_window", True))
        self.real_actions_enabled: bool = bool(config_runtime.get("real_actions_enabled", False))
        self.max_fps: int = int(config_runtime.get("max_fps", 30))

        self.orchestrator = (
            orchestrator if orchestrator is not None else SystemOrchestrator()
        )
        self.voice_worker = (
            voice_worker if voice_worker is not None else VoiceWorker()
        )

        # Set action executor enablement based on real_actions_enabled flag
        if self.orchestrator and hasattr(self.orchestrator, "action_executor") and self.orchestrator.action_executor:
            self.orchestrator.action_executor.enabled = self.real_actions_enabled

        self.cap: Optional[cv2.VideoCapture] = None
        self.running: bool = False
        self.last_action_msg: str = "None"

        logger.info(
            f"RealtimeController initialized | camera={self.camera_index}, "
            f"show_window={self.show_window}, real_actions={self.real_actions_enabled}"
        )

    def _set_actions_enabled(self, enable: bool, reason: str = "Unspecified") -> bool:
        """
        Single controlled Gateway method to set real computer action enablement.
        Logs action state transitions with exact caller and rationale.
        Resets gesture recognizer history buffer to prevent stale gesture carryover.
        """
        old_state = self.real_actions_enabled
        new_state = bool(enable)
        self.real_actions_enabled = new_state
        if self.orchestrator and hasattr(self.orchestrator, "action_executor") and self.orchestrator.action_executor:
            self.orchestrator.action_executor.enabled = new_state

        if old_state != new_state:
            state_str = "ENABLED (REAL OS CONTROL)" if new_state else "DISABLED (Observation Mode)"
            logger.info(
                f"ACTION STATE CHANGE:\n"
                f"real_actions_enabled: {old_state} -> {new_state}\n"
                f"Reason: {reason}\n"
                f"State: {state_str}"
            )

        # Clear temporal gesture smoothing history buffer upon state change
        if (
            self.orchestrator
            and hasattr(self.orchestrator, "gesture_recognizer")
            and self.orchestrator.gesture_recognizer
            and hasattr(self.orchestrator.gesture_recognizer, "reset_history")
        ):
            self.orchestrator.gesture_recognizer.reset_history()

        return self.real_actions_enabled

    def toggle_real_actions(self, enable: Optional[bool] = None, reason: str = "User pressed 'A'") -> bool:
        """
        Toggle or explicitly set the real computer action execution gate.
        """
        if enable is None:
            target_state = not self.real_actions_enabled
        else:
            target_state = enable
        return self._set_actions_enabled(target_state, reason=reason)

    def emergency_stop(self) -> ActionResult:
        """
        Triggers emergency stop: releases mouse buttons, stops orchestrator, and disables actions.
        """
        logger.warning("Emergency Stop triggered in RealtimeController!")
        self._set_actions_enabled(False, reason="ESC key / Emergency stop requested")
        act_res = self.orchestrator.emergency_stop()
        self.last_action_msg = "EMERGENCY STOP ACTIVATED"
        return act_res

    def draw_status_overlay(self, frame: np.ndarray, res: Optional[Any]) -> np.ndarray:
        """
        Draw clean, readable status information overlay on the video frame.
        """
        if frame is None:
            return frame

        overlay = frame.copy()
        h, w, _ = frame.shape

        # Semi-transparent background box for HUD status text
        cv2.rectangle(overlay, (10, 10), (450, 240), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        sys_state = self.orchestrator.state.value if self.orchestrator else "STOPPED"
        actions_str = "ENABLED (REAL OS CONTROL)" if self.real_actions_enabled else "DISABLED (Observation)"
        actions_color = (0, 255, 0) if self.real_actions_enabled else (0, 165, 255)

        gesture_name = res.gesture_raw if res else "NONE"
        gesture_conf = res.gesture_confidence if res else 0.0
        voice_str = res.voice_intent if res else "NONE"
        fusion_str = res.fusion_result.state.value if res and res.fusion_result else "NONE"
        val_str = res.validation_result.validation_state.value if res and res.validation_result else "NONE"
        executed_str = "YES" if res and res.executed else "NO"

        cv2.putText(frame, f"System     : {sys_state}", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        cv2.putText(frame, f"Actions    : {actions_str}", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.55, actions_color, 2)
        cv2.putText(frame, f"Gesture    : {gesture_name} ({gesture_conf:.2f})", (20, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        cv2.putText(frame, f"Voice      : {voice_str}", (20, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        cv2.putText(frame, f"Fusion     : {fusion_str}", (20, 135), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        cv2.putText(frame, f"Validation : {val_str}", (20, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        cv2.putText(frame, f"Executed?  : {executed_str}", (20, 185), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        cv2.putText(frame, f"Keys: [A]Toggle Actions  [ESC]Emergency  [Q]Quit", (20, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)

        return frame

    def run(self) -> None:
        """
        Main camera loop executing real-time multimodal control.
        Handles frame capture, voice retrieval, orchestrator processing, and display.
        """
        logger.info(f"Opening webcam device at index {self.camera_index}...")
        self.cap = cv2.VideoCapture(self.camera_index)

        if not self.cap.isOpened():
            logger.error(f"Failed to open webcam at index {self.camera_index}. Exiting safely.")
            self.cleanup()
            return

        self.running = True
        self.orchestrator.start()
        self.voice_worker.start()

        frame_delay = 1.0 / max(1, self.max_fps)

        try:
            while self.running and self.orchestrator.is_running():
                t_start = time.time()
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    logger.warning("Failed to read frame from webcam.")
                    time.sleep(0.05)
                    continue

                # Mirror frame horizontally for natural user interaction
                frame = cv2.flip(frame, 1)

                # Retrieve and consume latest VoiceCommand event
                voice_cmd = self.voice_worker.get_latest_command()
                if voice_cmd is not None:
                    v_type = voice_cmd.command_type.value if hasattr(voice_cmd, "command_type") else voice_cmd
                    logger.info(f"REALTIME CONTROLLER: [VOICE 5] RealtimeController forwarding = {v_type}")

                # Process single cycle through SystemOrchestrator pipeline
                res = self.orchestrator.process_once(frame=frame, voice_override=voice_cmd)

                # Check if STOP_CONTROL / SAFETY_OVERRIDE was triggered
                if res and res.fusion_result and (
                    res.fusion_result.fused_intent == "STOP_CONTROL"
                    or res.fusion_result.state.value == "SAFETY_OVERRIDE"
                ):
                    g_intent = getattr(res.fusion_result, "gesture_intent", None)
                    v_intent = getattr(res.fusion_result, "voice_intent", None)
                    source = "gesture" if g_intent == "STOP_CONTROL" else ("voice" if v_intent == "STOP_CONTROL" else "safety_override")
                    conf = getattr(res.fusion_result, "confidence", 1.0)
                    logger.warning(f"STOP_CONTROL detected | source={source}, confidence={conf}")

                    if self.real_actions_enabled:
                        self.toggle_real_actions(enable=False, reason=f"STOP_CONTROL safety pause detected from {source}")
                        logger.warning("STOP_CONTROL safety pause: Real computer actions disabled until explicitly re-enabled with 'A'.")

                # Draw HUD overlay
                if self.show_window:
                    frame = self.draw_status_overlay(frame, res)
                    cv2.imshow("Multimodal Control — Real-Time Interface", frame)

                    # Handle keyboard input
                    key = cv2.waitKey(1) & 0xFF
                    if key in (ord("q"), ord("Q")):
                        logger.info("Quit requested via 'Q' key.")
                        break
                    elif key == 27:  # ESC key
                        logger.warning("Emergency Stop requested via ESC key.")
                        self.emergency_stop()
                        break
                    elif key in (ord("a"), ord("A")):
                        self.toggle_real_actions(reason="User pressed 'A'")
                    elif key in (ord("r"), ord("R")):
                        self.orchestrator.start()

                # Maintain target FPS rate
                elapsed = time.time() - t_start
                if elapsed < frame_delay:
                    time.sleep(frame_delay - elapsed)

        except KeyboardInterrupt:
            logger.info("KeyboardInterrupt received in main loop.")
        except Exception as e:
            logger.error(f"Unexpected error in RealtimeController loop: {e}")
        finally:
            self.cleanup()

    def cleanup(self) -> None:
        """
        Safely releases webcam, closes OpenCV windows, stops background threads, and releases mouse buttons.
        """
        logger.info("Cleaning up RealtimeController resources...")
        self.running = False
        try:
            self.emergency_stop()
        except Exception:
            pass

        if self.voice_worker:
            self.voice_worker.stop()

        if self.orchestrator:
            self.orchestrator.stop()

        if self.cap and self.cap.isOpened():
            self.cap.release()
            self.cap = None

        if self.show_window:
            try:
                cv2.destroyAllWindows()
            except Exception:
                pass

        logger.info("RealtimeController resource cleanup completed successfully.")
