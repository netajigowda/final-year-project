"""
Unit tests for GestureRecognizer classification logic and temporal smoothing.
"""

import unittest
from typing import Dict, List, Any
from gesture.gesture_recognizer import GestureRecognizer


def create_mock_landmarks(
    open_fingers: List[str], pinch: bool = False, thumbs_up: bool = False
) -> List[Dict[str, float]]:
    """
    Creates synthetic 21 3D MediaPipe landmarks for testing.

    Args:
        open_fingers: List of fingers to extend ['thumb', 'index', 'middle', 'ring', 'pinky']
        pinch: If True, positions Thumb Tip and Index Tip together.
        thumbs_up: If True, positions Thumb extended upwards.
    """
    # Initialize base 21 landmarks
    landmarks = [{"x_norm": 0.5, "y_norm": 0.8, "cz": 0.0} for _ in range(21)]

    # Landmark 0: Wrist
    landmarks[0] = {"x_norm": 0.5, "y_norm": 0.8, "cz": 0.0}
    # Landmark 9: Middle MCP (Hand scale reference)
    landmarks[9] = {"x_norm": 0.5, "y_norm": 0.5, "cz": 0.0}

    # Default folded coordinates
    finger_configs = {
        "index": {"mcp": 5, "pip": 6, "tip": 8, "base_x": 0.4, "fold_y": 0.55, "ext_y": 0.2},
        "middle": {"mcp": 9, "pip": 10, "tip": 12, "base_x": 0.5, "fold_y": 0.55, "ext_y": 0.2},
        "ring": {"mcp": 13, "pip": 14, "tip": 16, "base_x": 0.6, "fold_y": 0.55, "ext_y": 0.2},
        "pinky": {"mcp": 17, "pip": 18, "tip": 20, "base_x": 0.7, "fold_y": 0.55, "ext_y": 0.2},
    }

    for name, cfg in finger_configs.items():
        pip_idx, tip_idx = cfg["pip"], cfg["tip"]
        is_extended = name in open_fingers
        landmarks[pip_idx] = {"x_norm": cfg["base_x"], "y_norm": 0.55, "cz": 0.0}
        target_y = cfg["ext_y"] if is_extended else cfg["fold_y"]
        landmarks[tip_idx] = {"x_norm": cfg["base_x"], "y_norm": target_y, "cz": 0.0}

    # Landmark 17 Pinky MCP
    landmarks[17] = {"x_norm": 0.7, "y_norm": 0.6, "cz": 0.0}
    # Landmark 2 Thumb MCP
    landmarks[2] = {"x_norm": 0.35, "y_norm": 0.7, "cz": 0.0}

    if thumbs_up:
        landmarks[4] = {"x_norm": 0.35, "y_norm": 0.3, "cz": 0.0} # Thumb tip high up
    elif "thumb" in open_fingers:
        landmarks[4] = {"x_norm": 0.15, "y_norm": 0.6, "cz": 0.0} # Extended sideways
    else:
        landmarks[4] = {"x_norm": 0.45, "y_norm": 0.65, "cz": 0.0} # Folded across

    if pinch:
        # Place Thumb Tip (4) and Index Tip (8) extremely close
        landmarks[4] = {"x_norm": 0.4, "y_norm": 0.2, "cz": 0.0}
        landmarks[8] = {"x_norm": 0.405, "y_norm": 0.205, "cz": 0.0}

    return landmarks


class TestGestureRecognizer(unittest.TestCase):
    """
    Test suite for GestureRecognizer classification logic and smoothing.
    """

    def setUp(self) -> None:
        self.recognizer = GestureRecognizer()

    def test_open_palm(self) -> None:
        landmarks = create_mock_landmarks(["thumb", "index", "middle", "ring", "pinky"])
        raw_gesture, confidence = self.recognizer.recognize_raw_gesture(landmarks)
        self.assertEqual(raw_gesture, "OPEN_PALM")
        self.assertGreaterEqual(confidence, 0.70)

    def test_fist(self) -> None:
        landmarks = create_mock_landmarks([])
        raw_gesture, confidence = self.recognizer.recognize_raw_gesture(landmarks)
        self.assertEqual(raw_gesture, "FIST")
        self.assertGreaterEqual(confidence, 0.70)

    def test_index_point(self) -> None:
        landmarks = create_mock_landmarks(["index"])
        raw_gesture, confidence = self.recognizer.recognize_raw_gesture(landmarks)
        self.assertEqual(raw_gesture, "INDEX_POINT")
        self.assertGreaterEqual(confidence, 0.70)

    def test_v_sign(self) -> None:
        landmarks = create_mock_landmarks(["index", "middle"])
        raw_gesture, confidence = self.recognizer.recognize_raw_gesture(landmarks)
        self.assertEqual(raw_gesture, "V_SIGN")
        self.assertGreaterEqual(confidence, 0.70)

    def test_thumbs_up(self) -> None:
        landmarks = create_mock_landmarks([], thumbs_up=True)
        raw_gesture, confidence = self.recognizer.recognize_raw_gesture(landmarks)
        self.assertEqual(raw_gesture, "THUMBS_UP")
        self.assertGreaterEqual(confidence, 0.70)

    def test_pinch(self) -> None:
        landmarks = create_mock_landmarks(["index"], pinch=True)
        raw_gesture, confidence = self.recognizer.recognize_raw_gesture(landmarks)
        self.assertEqual(raw_gesture, "PINCH")
        self.assertGreaterEqual(confidence, 0.70)

    def test_temporal_smoothing(self) -> None:
        self.recognizer.reset_history()
        landmarks_palm = create_mock_landmarks(["thumb", "index", "middle", "ring", "pinky"])

        # Feed 3 consecutive palm frames
        res1 = self.recognizer.recognize_gesture(landmarks_palm)
        res2 = self.recognizer.recognize_gesture(landmarks_palm)
        res3 = self.recognizer.recognize_gesture(landmarks_palm)

        self.assertEqual(res3["gesture"], "OPEN_PALM")
        self.assertGreater(res3["confidence"], 0.70)


if __name__ == "__main__":
    unittest.main()
