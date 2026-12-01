"""
Multimodal Fusion Module.

Combines gesture intents (Part 2) and voice intents (Part 4) into a unified,
safe, and explainable decision output (FusionResult).

Enforces strict safety principles:
- AGREEMENT -> clear fused intent (safe_to_execute = True)
- CONFLICT -> unresolved output (fused_intent = UNKNOWN, safe_to_execute = False)
- LOW_CONFIDENCE -> ignored or flagged as LOW_CONFIDENCE
- SAFETY_OVERRIDE -> STOP_CONTROL priority override

PURE DECISION LAYER ONLY: Does NOT execute physical OS actions or import pyautogui/subprocess.
"""

from typing import Any, Dict, Optional, Union

from fusion.fusion_result import FusionResult, FusionState
from utils.config_loader import load_config
from utils.logger import logger
from voice.voice_command import VoiceCommand, VoiceCommandType

# Mapping from Part 2 gestures to abstract control intents
GESTURE_TO_INTENT: Dict[str, str] = {
    "PINCH": "LEFT_CLICK",
    "V_SIGN": "RIGHT_CLICK",
    "FIST": "DRAG",
    "INDEX_POINT": "MOVE_CURSOR",
    "OPEN_PALM": "STOP_CONTROL",
    "THUMBS_UP": "NEUTRAL",
    "UNKNOWN": "UNKNOWN",
}


class MultimodalFusion:
    """
    Multimodal Fusion Decision Engine.
    Combines structured gesture and voice inputs deterministically.
    """

    def __init__(self, config_path: str = "config/config.json") -> None:
        """
        Initializes MultimodalFusion with configuration parameters.

        Args:
            config_path (str): Path to configuration JSON file.
        """
        self.config_path = config_path
        self.config = load_config(config_path)

        fusion_cfg = self.config.get("fusion", {})
        gesture_cfg = self.config.get("gesture_recognition", {})

        self.enabled: bool = bool(fusion_cfg.get("enabled", True))
        self.gesture_confidence_threshold: float = float(
            fusion_cfg.get(
                "gesture_confidence_threshold",
                gesture_cfg.get("confidence_threshold", 0.70),
            )
        )

        logger.info(
            f"MultimodalFusion initialized | enabled={self.enabled}, "
            f"gesture_threshold={self.gesture_confidence_threshold}"
        )

    def _extract_gesture_info(
        self, gesture_input: Optional[Union[Dict[str, Any], str]]
    ) -> tuple[str, str, float]:
        """
        Extracts (raw_gesture, abstract_intent, confidence) from gesture input.
        """
        if not gesture_input:
            return "UNKNOWN", "UNKNOWN", 0.0

        if isinstance(gesture_input, str):
            raw_gesture = gesture_input
            confidence = 1.0
        elif isinstance(gesture_input, dict):
            raw_gesture = str(gesture_input.get("gesture", "UNKNOWN"))
            confidence = float(gesture_input.get("confidence", 0.0))
        else:
            return "UNKNOWN", "UNKNOWN", 0.0

        intent = GESTURE_TO_INTENT.get(raw_gesture, "UNKNOWN")
        return raw_gesture, intent, confidence

    def _extract_voice_info(
        self, voice_input: Optional[Union[VoiceCommand, Dict[str, Any], str]]
    ) -> tuple[str, Optional[str], bool]:
        """
        Extracts (voice_intent, query, is_recognized) from voice input.
        """
        if not voice_input:
            return "NONE", None, False

        if isinstance(voice_input, VoiceCommand):
            intent_val = voice_input.command_type.value
            return intent_val, voice_input.query, voice_input.is_recognized

        if isinstance(voice_input, dict):
            intent_val = str(voice_input.get("command", voice_input.get("intent", "NONE")))
            query = voice_input.get("query")
            is_recognized = bool(voice_input.get("is_recognized", intent_val not in ("NONE", "UNKNOWN")))
            return intent_val, query, is_recognized

        if isinstance(voice_input, str):
            return voice_input, None, voice_input not in ("NONE", "UNKNOWN")

        return "NONE", None, False

    def fuse(
        self,
        gesture_input: Optional[Union[Dict[str, Any], str]] = None,
        voice_input: Optional[Union[VoiceCommand, Dict[str, Any], str]] = None,
    ) -> FusionResult:
        """
        Main fusion function. Combines gesture intent and voice intent into a FusionResult.

        Args:
            gesture_input: Recognized gesture dict or gesture string.
            voice_input: VoiceCommand object, voice dict, or command string.

        Returns:
            FusionResult: Consolidated decision output.
        """
        raw_gesture, g_intent, g_conf = self._extract_gesture_info(gesture_input)
        v_intent, v_query, v_rec = self._extract_voice_info(voice_input)

        logger.debug(
            f"Fusion Input | Gesture: '{raw_gesture}'->'{g_intent}' (conf={g_conf:.2f}), "
            f"Voice: '{v_intent}' (rec={v_rec}, query='{v_query}')"
        )

        # 1. SAFETY OVERRIDE: STOP_CONTROL priority
        if g_intent == "STOP_CONTROL" or v_intent == "STOP_CONTROL":
            logger.info("Fusion Decision: SAFETY_OVERRIDE (STOP_CONTROL asserted).")
            return FusionResult(
                fused_intent="STOP_CONTROL",
                state=FusionState.SAFETY_OVERRIDE,
                confidence=1.0,
                gesture_intent=g_intent if g_intent != "UNKNOWN" else None,
                voice_intent=v_intent if v_intent != "NONE" else None,
                is_conflict=False,
                safe_to_execute=True,
                reason="Safety override: STOP_CONTROL asserted",
            )

        # Evaluate Gesture Validity
        g_is_valid = (
            g_intent not in ("UNKNOWN", "NEUTRAL")
            and g_conf >= self.gesture_confidence_threshold
        )
        g_is_low_conf = (
            g_intent not in ("UNKNOWN", "NEUTRAL")
            and g_conf < self.gesture_confidence_threshold
        )

        # Evaluate Voice Validity
        v_is_valid = v_rec and v_intent not in ("NONE", "UNKNOWN")

        # 2. LOW CONFIDENCE GESTURE HANDLING
        if g_is_low_conf:
            logger.info(f"Gesture '{raw_gesture}' has low confidence ({g_conf:.2f} < {self.gesture_confidence_threshold}).")
            if v_is_valid:
                # Discard low-confidence gesture to prevent false conflict with valid voice
                return FusionResult(
                    fused_intent=v_intent,
                    state=FusionState.VOICE_ONLY,
                    confidence=1.0,
                    gesture_intent=g_intent,
                    voice_intent=v_intent,
                    query=v_query,
                    is_conflict=False,
                    safe_to_execute=True,
                    reason=f"Voice-only intent '{v_intent}' (low-confidence gesture '{g_intent}' ignored)",
                )
            else:
                return FusionResult(
                    fused_intent="UNKNOWN",
                    state=FusionState.LOW_CONFIDENCE,
                    confidence=g_conf,
                    gesture_intent=g_intent,
                    voice_intent=v_intent if v_intent != "NONE" else None,
                    is_conflict=False,
                    safe_to_execute=False,
                    reason=f"Gesture confidence {g_conf:.2f} below threshold {self.gesture_confidence_threshold}",
                )

        # 3. BOTH MODALITIES VALID (Check Agreement vs Conflict)
        if g_is_valid and v_is_valid:
            if g_intent == v_intent:
                logger.info(f"Fusion Decision: AGREEMENT on '{g_intent}'.")
                return FusionResult(
                    fused_intent=g_intent,
                    state=FusionState.AGREEMENT,
                    confidence=g_conf,
                    gesture_intent=g_intent,
                    voice_intent=v_intent,
                    query=v_query,
                    is_conflict=False,
                    safe_to_execute=True,
                    reason=f"Multimodal agreement on '{g_intent}'",
                )
            else:
                logger.warning(f"Fusion Decision: CONFLICT between gesture '{g_intent}' and voice '{v_intent}'.")
                return FusionResult(
                    fused_intent="UNKNOWN",
                    state=FusionState.CONFLICT,
                    confidence=0.0,
                    gesture_intent=g_intent,
                    voice_intent=v_intent,
                    query=v_query,
                    is_conflict=True,
                    safe_to_execute=False,
                    reason=f"Conflicting multimodal inputs: gesture '{g_intent}' vs voice '{v_intent}'",
                )

        # 4. GESTURE ONLY
        if g_is_valid and not v_is_valid:
            logger.info(f"Fusion Decision: GESTURE_ONLY ('{g_intent}').")
            return FusionResult(
                fused_intent=g_intent,
                state=FusionState.GESTURE_ONLY,
                confidence=g_conf,
                gesture_intent=g_intent,
                voice_intent=None,
                is_conflict=False,
                safe_to_execute=True,
                reason=f"Gesture-only intent '{g_intent}'",
            )

        # 5. VOICE ONLY
        if v_is_valid and not g_is_valid:
            logger.info(f"Fusion Decision: VOICE_ONLY ('{v_intent}').")
            return FusionResult(
                fused_intent=v_intent,
                state=FusionState.VOICE_ONLY,
                confidence=1.0,
                gesture_intent=None,
                voice_intent=v_intent,
                query=v_query,
                is_conflict=False,
                safe_to_execute=True,
                reason=f"Voice-only intent '{v_intent}'",
            )

        # 6. NO INPUT / ALL UNKNOWN
        logger.info("Fusion Decision: NO_INPUT.")
        return FusionResult(
            fused_intent="UNKNOWN",
            state=FusionState.NO_INPUT,
            confidence=0.0,
            gesture_intent=g_intent if g_intent != "UNKNOWN" else None,
            voice_intent=v_intent if v_intent != "NONE" else None,
            is_conflict=False,
            safe_to_execute=False,
            reason="No valid multimodal input provided",
        )
