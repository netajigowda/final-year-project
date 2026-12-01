"""
Gesture Recognizer Module.

Classifies MediaPipe hand landmarks into distinct gestures:
- OPEN_PALM
- FIST
- INDEX_POINT
- PINCH
- V_SIGN
- THUMBS_UP
- UNKNOWN

Uses scale-invariant relative landmark distances, rule-based scoring,
and temporal frame smoothing/debouncing.
"""

import math
from collections import Counter, deque
from typing import Any, Dict, List, Optional, Tuple

from utils.config_loader import load_config
from utils.logger import logger


class GestureRecognizer:
    """
    Rule-based Hand Gesture Recognizer with Scale Invariance and Temporal Smoothing.
    """

    def __init__(self, config_path: str = "config/config.json") -> None:
        """
        Initializes GestureRecognizer with configuration parameters and history buffer.

        Args:
            config_path (str): Path to configuration JSON file.
        """
        self.config_path = config_path
        self.config = load_config(config_path)

        gesture_cfg = self.config.get("gesture_recognition", {})
        self.confidence_threshold: float = float(gesture_cfg.get("confidence_threshold", 0.70))
        self.smoothing_frame_count: int = int(gesture_cfg.get("smoothing_frame_count", 5))
        self.pinch_threshold_ratio: float = float(gesture_cfg.get("pinch_threshold_ratio", 0.35))
        self.finger_extension_ratio: float = float(gesture_cfg.get("finger_extension_ratio", 1.1))

        # Temporal smoothing buffer stores (gesture_name, confidence) for recent N frames
        self.history: deque = deque(maxlen=self.smoothing_frame_count)

        logger.info(
            f"GestureRecognizer initialized | threshold={self.confidence_threshold}, "
            f"smoothing_frames={self.smoothing_frame_count}, pinch_ratio={self.pinch_threshold_ratio}"
        )

    def reset_history(self) -> None:
        """
        Clears the temporal smoothing history buffer.
        """
        self.history.clear()

    @staticmethod
    def _get_coords(lm: Dict[str, Any]) -> Tuple[float, float, float]:
        """
        Extracts 3D coordinates (x, y, z) from a landmark dictionary or object.
        """
        if isinstance(lm, dict):
            return (
                float(lm.get("x_norm", lm.get("cx", 0.0))),
                float(lm.get("y_norm", lm.get("cy", 0.0))),
                float(lm.get("cz", 0.0)),
            )
        return (
            getattr(lm, "x", getattr(lm, "x_norm", 0.0)),
            getattr(lm, "y", getattr(lm, "y_norm", 0.0)),
            getattr(lm, "z", 0.0),
        )

    @classmethod
    def _dist(cls, lm1: Dict[str, Any], lm2: Dict[str, Any]) -> float:
        """
        Calculates 3D Euclidean distance between two landmarks.
        """
        x1, y1, z1 = cls._get_coords(lm1)
        x2, y2, z2 = cls._get_coords(lm2)
        return math.sqrt((x1 - x2) ** 2 + (y1 - y2) ** 2 + (z1 - z2) ** 2)

    def _determine_finger_states(
        self, landmark_list: List[Dict[str, Any]], hand_scale: float
    ) -> Dict[str, bool]:
        """
        Determines whether each finger (thumb, index, middle, ring, pinky) is extended.

        Scale-invariant relative comparisons:
        - Index/Middle/Ring/Pinky: Distance from Wrist (0) to Tip > Distance from Wrist (0) to PIP * ratio
        - Thumb: Distance from Thumb Tip (4) to Pinky MCP (17) vs Thumb MCP (2) to Pinky MCP (17)

        Returns:
            Dict[str, bool]: Mapping of finger names to extension boolean status.
        """
        wrist = landmark_list[0]

        # Finger landmark indices: (Tip, PIP)
        finger_indices = {
            "index": (8, 6),
            "middle": (12, 10),
            "ring": (16, 14),
            "pinky": (20, 18),
        }

        states: Dict[str, bool] = {}

        for finger_name, (tip_idx, pip_idx) in finger_indices.items():
            dist_tip = self._dist(wrist, landmark_list[tip_idx])
            dist_pip = self._dist(wrist, landmark_list[pip_idx])
            states[finger_name] = dist_tip > (dist_pip * self.finger_extension_ratio)

        # Thumb extension check relative to Pinky MCP (17)
        pinky_mcp = landmark_list[17]
        dist_thumb_tip = self._dist(landmark_list[4], pinky_mcp)
        dist_thumb_mcp = self._dist(landmark_list[2], pinky_mcp)
        states["thumb"] = dist_thumb_tip > (dist_thumb_mcp * 1.15)

        return states

    def recognize_raw_gesture(
        self, landmark_list: List[Dict[str, Any]]
    ) -> Tuple[str, float]:
        """
        Classifies raw gesture for a single frame without temporal smoothing.

        Args:
            landmark_list (List[Dict[str, Any]]): 21 landmark points from HandDetector.

        Returns:
            Tuple[str, float]: (Gesture Name, Calculated Rule Confidence [0.0..1.0])
        """
        if not landmark_list or len(landmark_list) < 21:
            return "UNKNOWN", 0.0

        # Hand scale reference: distance from Wrist (0) to Middle MCP (9)
        wrist = landmark_list[0]
        middle_mcp = landmark_list[9]
        hand_scale = self._dist(wrist, middle_mcp)
        if hand_scale < 1e-5:
            hand_scale = 1.0

        # Determine individual finger extension states
        states = self._determine_finger_states(landmark_list, hand_scale)
        thumb_ext = states["thumb"]
        index_ext = states["index"]
        middle_ext = states["middle"]
        ring_ext = states["ring"]
        pinky_ext = states["pinky"]

        extended_count = sum(states.values())

        # 1. PINCH Gesture: Thumb Tip (4) and Index Tip (8) close together
        pinch_dist_norm = self._dist(landmark_list[4], landmark_list[8]) / hand_scale
        if pinch_dist_norm < self.pinch_threshold_ratio:
            confidence = max(
                0.0,
                min(1.0, 1.0 - (pinch_dist_norm / self.pinch_threshold_ratio) * 0.35),
            )
            return "PINCH", confidence

        # 2. THUMBS_UP Gesture: Thumb extended upward, other 4 fingers folded
        if thumb_ext and not index_ext and not middle_ext and not ring_ext and not pinky_ext:
            thumb_tip_y = self._get_coords(landmark_list[4])[1]
            thumb_mcp_y = self._get_coords(landmark_list[2])[1]
            wrist_y = self._get_coords(landmark_list[0])[1]

            if thumb_tip_y < thumb_mcp_y or thumb_tip_y < wrist_y:
                return "THUMBS_UP", 0.95

        # 3. OPEN_PALM Gesture: All or 4/5 fingers extended
        if extended_count >= 4 and index_ext and middle_ext and ring_ext:
            confidence = 1.0 if extended_count == 5 else 0.85
            return "OPEN_PALM", confidence

        # 4. FIST Gesture: All 5 fingers folded (or no finger extended)
        if extended_count == 0 or (not thumb_ext and not index_ext and not middle_ext and not ring_ext and not pinky_ext):
            return "FIST", 1.0

        # 5. INDEX_POINT Gesture: Index extended, Middle, Ring, Pinky folded
        if index_ext and not middle_ext and not ring_ext and not pinky_ext:
            confidence = 1.0 if not thumb_ext else 0.85
            return "INDEX_POINT", confidence

        # 6. V_SIGN Gesture: Index + Middle extended, Ring + Pinky folded
        if index_ext and middle_ext and not ring_ext and not pinky_ext:
            tip_dist = self._dist(landmark_list[8], landmark_list[12]) / hand_scale
            if tip_dist > 0.15:
                confidence = 1.0 if not thumb_ext else 0.85
                return "V_SIGN", confidence

        return "UNKNOWN", 0.0

    def recognize_gesture(
        self, landmark_list: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Main entry point. Recognizes hand gesture and applies temporal smoothing.

        Args:
            landmark_list (List[Dict[str, Any]]): Hand landmarks from HandDetector.

        Returns:
            Dict[str, Any]: Structured dictionary with keys:
                - gesture (str): Final smoothed gesture name
                - confidence (float): Rule confidence score
                - raw_gesture (str): Single-frame raw gesture name
                - raw_confidence (float): Single-frame raw confidence
        """
        if not landmark_list or len(landmark_list) < 21:
            self.history.append(("UNKNOWN", 0.0))
            return {
                "gesture": "UNKNOWN",
                "confidence": 0.0,
                "raw_gesture": "UNKNOWN",
                "raw_confidence": 0.0,
            }

        raw_gesture, raw_confidence = self.recognize_raw_gesture(landmark_list)

        # Apply confidence threshold filter to raw gesture
        if raw_confidence < self.confidence_threshold:
            filtered_gesture = "UNKNOWN"
            filtered_confidence = 0.0
        else:
            filtered_gesture = raw_gesture
            filtered_confidence = raw_confidence

        # Add to temporal sliding history buffer
        self.history.append((filtered_gesture, filtered_confidence))

        # Perform majority voting across temporal history
        gestures_in_window = [g for g, _ in self.history]
        counts = Counter(gestures_in_window)
        most_common_gesture, count = counts.most_common(1)[0]

        # Require majority occurrence in window (e.g., 3 out of 5 frames)
        required_votes = (self.smoothing_frame_count // 2) + 1
        if most_common_gesture != "UNKNOWN" and count >= required_votes:
            matching_confidences = [
                conf for g, conf in self.history if g == most_common_gesture
            ]
            avg_confidence = (
                sum(matching_confidences) / len(matching_confidences)
                if matching_confidences
                else 0.0
            )
            final_gesture = most_common_gesture
            final_confidence = round(avg_confidence, 2)
        else:
            final_gesture = "UNKNOWN"
            final_confidence = 0.0

        return {
            "gesture": final_gesture,
            "confidence": final_confidence,
            "raw_gesture": raw_gesture,
            "raw_confidence": round(raw_confidence, 2),
        }

    def recognize(self, landmark_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Alias for recognize_gesture to maintain compatibility with SystemOrchestrator.

        Args:
            landmark_list (List[Dict[str, Any]]): Hand landmarks.

        Returns:
            Dict[str, Any]: Gesture recognition dictionary.
        """
        return self.recognize_gesture(landmark_list)
