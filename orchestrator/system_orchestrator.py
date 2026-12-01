"""
System Orchestrator module for Part 9 — End-to-End Multimodal System Integration.
Coordinates Parts 1–8 into a unified processing pipeline without duplicating logic,
bypassing validation, or directly calling PyAutoGUI.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional, Tuple, Union

from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from context.context_manager import ContextIntentResult, ContextManager
from fusion.fusion_result import FusionResult
from fusion.multimodal_fusion import MultimodalFusion
from gesture.gesture_recognizer import GestureRecognizer
from gesture.hand_detector import HandDetector
from safety.intent_validator import IntentValidator
from safety.validation_result import ValidationResult, ValidationState
from utils.config_loader import load_config
from utils.logger import logger
from voice.voice_recognizer import VoiceRecognizer

_DEFAULT_VOICE = object()


class SystemState(Enum):
    """
    System lifecycle states.
    """
    STOPPED = "STOPPED"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"


@dataclass
class OrchestratorResult:
    """
    Structured outcome of a single orchestrator processing cycle.
    """
    processed: bool
    system_state: SystemState
    gesture_raw: str = "UNKNOWN"
    gesture_intent: str = "UNKNOWN"
    gesture_confidence: float = 0.0
    voice_command: Optional[Any] = None
    voice_intent: str = "NONE"
    fusion_result: Optional[FusionResult] = None
    context_result: Optional[ContextIntentResult] = None
    validation_result: Optional[ValidationResult] = None
    action_result: Optional[ActionResult] = None
    executed: bool = False
    message: str = ""

    def to_dict(self) -> dict:
        """
        Convert OrchestratorResult to a dictionary.
        """
        return {
            "processed": self.processed,
            "system_state": self.system_state.value,
            "gesture_raw": self.gesture_raw,
            "gesture_intent": self.gesture_intent,
            "gesture_confidence": self.gesture_confidence,
            "voice_intent": self.voice_intent,
            "fusion_state": self.fusion_result.state.value if self.fusion_result else None,
            "fused_intent": self.fusion_result.fused_intent if self.fusion_result else None,
            "validation_state": self.validation_result.validation_state.value if self.validation_result else None,
            "executed": self.executed,
            "message": self.message,
        }


class SystemOrchestrator:
    """
    Coordinates end-to-end multimodal control pipeline across Parts 1–8.
    ActionExecutor is the single final gateway for all computer actions.
    """

    def __init__(
        self,
        hand_detector: Optional[Any] = None,
        gesture_recognizer: Optional[Any] = None,
        voice_recognizer: Optional[Any] = None,
        fusion: Optional[Any] = None,
        context_manager: Optional[Any] = None,
        validator: Optional[Any] = None,
        action_executor: Optional[Any] = None,
        config: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize the SystemOrchestrator with dependency injection support for unit testing.
        """
        if config is None:
            full_config = load_config()
            config = full_config.get("orchestrator", {})

        self.enabled: bool = bool(config.get("enabled", True))
        self.state: SystemState = SystemState.STOPPED

        # Instantiate default components if not explicitly provided
        self.hand_detector = hand_detector if hand_detector is not None else HandDetector()
        self.gesture_recognizer = (
            gesture_recognizer if gesture_recognizer is not None else GestureRecognizer()
        )
        self.voice_recognizer = (
            voice_recognizer if voice_recognizer is not None else VoiceRecognizer()
        )
        self.fusion = fusion if fusion is not None else MultimodalFusion()
        self.context_manager = (
            context_manager if context_manager is not None else ContextManager()
        )
        self.validator = validator if validator is not None else IntentValidator()
        self.action_executor = (
            action_executor if action_executor is not None else ActionExecutor()
        )

        logger.info(f"SystemOrchestrator initialized | enabled={self.enabled}, state={self.state.value}")

    def start(self) -> None:
        """
        Start the orchestrator pipeline.
        """
        self.state = SystemState.RUNNING
        logger.info("SystemOrchestrator started. Lifecycle state: RUNNING")

    def stop(self) -> None:
        """
        Stop the orchestrator pipeline.
        """
        self.state = SystemState.STOPPED
        logger.info("SystemOrchestrator stopped. Lifecycle state: STOPPED")

    def is_running(self) -> bool:
        """
        Return True if system is running.
        """
        return self.state == SystemState.RUNNING

    def emergency_stop(self) -> ActionResult:
        """
        Triggers emergency STOP_CONTROL action release and changes system state to STOPPED.
        """
        self.state = SystemState.STOPPED
        logger.warning("Emergency stop triggered. Stopping system orchestrator...")
        val_stop = ValidationResult(
            is_valid=True,
            is_safe=True,
            requires_confirmation=False,
            intent="STOP_CONTROL",
            confidence=1.0,
            reason="Emergency stop button activated",
            validation_state=ValidationState.SAFETY_OVERRIDE,
        )
        return self.action_executor.execute(val_stop)

    def process_once(
        self,
        frame: Optional[Any] = None,
        voice_override: Any = _DEFAULT_VOICE,
        coordinates: Optional[Tuple[int, int]] = None,
    ) -> OrchestratorResult:
        """
        Processes one full pipeline cycle:
        Camera/Hand -> Gesture -> Voice -> Fusion -> Context -> Validation -> Action.

        Returns structured OrchestratorResult. Does NOT call PyAutoGUI directly.
        """
        if self.state != SystemState.RUNNING:
            return OrchestratorResult(
                processed=False,
                system_state=self.state,
                message="System is stopped. Call start() to begin processing.",
                executed=False,
            )

        try:
            # 1. Gesture Recognition via HandDetector & GestureRecognizer
            if frame is not None and self.hand_detector is not None:
                processed_frame = self.hand_detector.find_hands(frame, draw=False)
                if self.hand_detector.has_hand_detected():
                    landmarks = self.hand_detector.find_positions(processed_frame)
                    gesture_output = self.gesture_recognizer.recognize(landmarks) if self.gesture_recognizer else {"gesture": "UNKNOWN", "confidence": 0.0}
                else:
                    gesture_output = {"gesture": "UNKNOWN", "confidence": 0.0}
                    if self.gesture_recognizer and hasattr(self.gesture_recognizer, "history") and hasattr(self.gesture_recognizer.history, "append"):
                        self.gesture_recognizer.history.append(("UNKNOWN", 0.0))
            else:
                gesture_output = {"gesture": "UNKNOWN", "confidence": 0.0}
                if self.gesture_recognizer and hasattr(self.gesture_recognizer, "history") and hasattr(self.gesture_recognizer.history, "append"):
                    self.gesture_recognizer.history.append(("UNKNOWN", 0.0))

            gesture_raw = str(gesture_output.get("gesture", "UNKNOWN"))
            gesture_confidence = float(gesture_output.get("confidence", 0.0))

            # 2. Voice Input Processing
            if voice_override is not _DEFAULT_VOICE:
                voice_input = voice_override
                if voice_input is not None:
                    v_str = voice_input.command_type.value if hasattr(voice_input, "command_type") else str(voice_input)
                    logger.info(f"SYSTEM ORCHESTRATOR: [VOICE 6] SystemOrchestrator voice_override = {v_str}")
            elif self.voice_recognizer is not None and getattr(self.voice_recognizer, "enabled", True):
                try:
                    voice_input = self.voice_recognizer.listen_and_recognize()
                except Exception as e:
                    logger.warning(f"Voice recognition error in orchestrator: {e}")
                    voice_input = None
            else:
                voice_input = None

            # 3. Multimodal Fusion
            fusion_result: FusionResult = self.fusion.fuse(
                gesture_input=gesture_output, voice_input=voice_input
            )

            # 4. Context Management
            context_result: ContextIntentResult = self.context_manager.update(fusion_result)

            # 5. Intent Validation
            validation_result: ValidationResult = self.validator.validate(context_result)

            # Log pipeline steps 7-9 when a non-trivial intent is being processed
            if fusion_result and fusion_result.fused_intent not in ("NONE", "UNKNOWN"):
                logger.info(f"[VOICE 7] Fusion result = {fusion_result.state.value} fused_intent={fusion_result.fused_intent}")
                logger.info(f"[VOICE 8] Context result = {context_result.intent}")
                logger.info(f"[VOICE 9] Validation result = {validation_result.validation_state.value} is_valid={validation_result.is_valid} is_safe={validation_result.is_safe}")

            # 6. Safety Override & STOP_CONTROL Check
            if (
                fusion_result.fused_intent == "STOP_CONTROL"
                or fusion_result.state.value == "SAFETY_OVERRIDE"
                or validation_result.intent == "STOP_CONTROL"
            ):
                action_result = self.action_executor.execute(validation_result)
                logger.warning("STOP_CONTROL safety pause processed. Mouse buttons released, actions paused.")
                return OrchestratorResult(
                    processed=True,
                    system_state=self.state,
                    gesture_raw=gesture_raw,
                    gesture_intent=fusion_result.gesture_intent,
                    gesture_confidence=gesture_confidence,
                    voice_command=voice_input,
                    voice_intent=fusion_result.voice_intent,
                    fusion_result=fusion_result,
                    context_result=context_result,
                    validation_result=validation_result,
                    action_result=action_result,
                    executed=action_result.executed,
                    message="Safety STOP_CONTROL active. Actions paused, mouse released.",
                )

            # 7. Action Execution via ActionExecutor
            if validation_result.is_valid and validation_result.is_safe:
                if validation_result.requires_confirmation:
                    action_result = ActionResult(
                        success=False,
                        action=validation_result.intent,
                        message="Sensitive action requires user confirmation. Execution blocked.",
                        executed=False,
                    )
                else:
                    action_result = self.action_executor.execute(
                        validation_result, coordinates=coordinates
                    )
            else:
                action_result = ActionResult(
                    success=False,
                    action=validation_result.intent,
                    message=f"Action blocked by validation gate: {validation_result.reason}",
                    executed=False,
                )

            return OrchestratorResult(
                processed=True,
                system_state=self.state,
                gesture_raw=gesture_raw,
                gesture_intent=fusion_result.gesture_intent,
                gesture_confidence=gesture_confidence,
                voice_command=voice_input,
                voice_intent=fusion_result.voice_intent,
                fusion_result=fusion_result,
                context_result=context_result,
                validation_result=validation_result,
                action_result=action_result,
                executed=action_result.executed,
                message=action_result.message,
            )

        except Exception as e:
            logger.error(f"Error during orchestrator cycle execution: {e}")
            return OrchestratorResult(
                processed=False,
                system_state=self.state,
                message=f"Error processing cycle: {e}",
                executed=False,
            )
