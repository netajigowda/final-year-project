"""
Hand Detector Module using MediaPipe and OpenCV.
Supports both classic MediaPipe solutions API (mp.solutions.hands)
and modern MediaPipe Tasks API (mp.tasks.vision.HandLandmarker) for maximum compatibility.
"""

import os
import sys
import urllib.request
from typing import List, Dict, Any, Optional

import cv2
import mediapipe as mp
import numpy as np

from utils.logger import logger

# Hand connections (pairs of landmark indices) for fallback drawing
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),        # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),        # Index finger
    (5, 9), (9, 10), (10, 11), (11, 12),   # Middle finger
    (9, 13), (13, 14), (14, 15), (15, 16), # Ring finger
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20) # Pinky
]

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
MODEL_FILENAME = "hand_landmarker.task"


class HandDetector:
    """
    HandDetector encapsulates hand landmark detection using MediaPipe.
    Compatible with classic mp.solutions and modern mp.tasks.vision.
    """

    def __init__(
        self,
        static_image_mode: bool = False,
        max_num_hands: int = 2,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        """
        Initializes MediaPipe Hands or HandLandmarker based on environment support.
        """
        self.static_image_mode = static_image_mode
        self.max_num_hands = max_num_hands
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence

        self.mode = None
        self.hands_solution = None
        self.landmarker = None
        self.results = None
        self.hand_landmarks_list = []

        try:
            # Check if classic mp.solutions.hands is available
            if hasattr(mp, "solutions") and hasattr(mp.solutions, "hands"):
                self.mp_hands = mp.solutions.hands
                self.mp_draw = mp.solutions.drawing_utils
                self.mp_drawing_styles = getattr(mp.solutions, "drawing_styles", None)

                self.hands_solution = self.mp_hands.Hands(
                    static_image_mode=self.static_image_mode,
                    max_num_hands=self.max_num_hands,
                    min_detection_confidence=self.min_detection_confidence,
                    min_tracking_confidence=self.min_tracking_confidence,
                )
                self.mode = "solutions"
                logger.info("MediaPipe HandDetector (solutions API) initialized successfully.")

            # Fallback to modern mp.tasks.vision API (used in MediaPipe 0.10+ / Python 3.14)
            elif hasattr(mp, "tasks") and hasattr(mp.tasks, "vision"):
                self._ensure_model_downloaded()

                base_options = mp.tasks.BaseOptions(model_asset_path=MODEL_FILENAME)
                running_mode = (
                    mp.tasks.vision.RunningMode.IMAGE
                    if static_image_mode
                    else mp.tasks.vision.RunningMode.IMAGE
                )

                options = mp.tasks.vision.HandLandmarkerOptions(
                    base_options=base_options,
                    running_mode=running_mode,
                    num_hands=self.max_num_hands,
                    min_hand_detection_confidence=self.min_detection_confidence,
                    min_hand_presence_confidence=self.min_tracking_confidence,
                    min_tracking_confidence=self.min_tracking_confidence,
                )
                self.landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
                self.mode = "tasks"
                logger.info("MediaPipe HandDetector (Tasks API) initialized successfully.")
            else:
                raise AttributeError("MediaPipe does not export 'solutions' or 'tasks.vision'.")

        except Exception as e:
            logger.error(f"Failed to initialize MediaPipe HandDetector: {e}")
            raise RuntimeError(f"MediaPipe initialization failure: {e}") from e

    def _ensure_model_downloaded(self) -> None:
        """
        Ensures hand_landmarker.task model file exists locally for Tasks API.
        """
        if not os.path.exists(MODEL_FILENAME):
            logger.info(f"Model file '{MODEL_FILENAME}' not found. Downloading from Google CDN...")
            try:
                urllib.request.urlretrieve(MODEL_URL, MODEL_FILENAME)
                logger.info(f"Successfully downloaded '{MODEL_FILENAME}'.")
            except Exception as download_err:
                logger.error(f"Failed to download model file '{MODEL_FILENAME}': {download_err}")
                raise RuntimeError(
                    f"Model file download failed. Please manually download from {MODEL_URL} and save as '{MODEL_FILENAME}'."
                ) from download_err

    def find_hands(self, frame: np.ndarray, draw: bool = True) -> np.ndarray:
        """
        Processes a BGR image frame to detect hands and optionally draw landmarks.

        Args:
            frame (np.ndarray): Input video frame in BGR format.
            draw (bool): Whether to draw landmark points and connections. Default True.

        Returns:
            np.ndarray: Video frame annotated with hand landmarks if draw is True.
        """
        if frame is None or frame.size == 0:
            logger.warning("Empty or invalid frame passed to HandDetector.")
            return frame

        # Convert BGR (OpenCV format) to RGB (MediaPipe format)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        self.hand_landmarks_list = []

        if self.mode == "solutions":
            self.results = self.hands_solution.process(frame_rgb)
            if self.results and self.results.multi_hand_landmarks:
                self.hand_landmarks_list = self.results.multi_hand_landmarks
                if draw:
                    for hand_landmarks in self.results.multi_hand_landmarks:
                        if self.mp_drawing_styles:
                            try:
                                self.mp_draw.draw_landmarks(
                                    frame,
                                    hand_landmarks,
                                    self.mp_hands.HAND_CONNECTIONS,
                                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                                    self.mp_drawing_styles.get_default_hand_connections_style(),
                                )
                            except Exception:
                                self.mp_draw.draw_landmarks(
                                    frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS
                                )
                        else:
                            self.mp_draw.draw_landmarks(
                                frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS
                            )

        elif self.mode == "tasks":
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
            self.results = self.landmarker.detect(mp_image)
            if self.results and self.results.hand_landmarks:
                self.hand_landmarks_list = self.results.hand_landmarks
                if draw:
                    h, w, _ = frame.shape
                    for hand_landmarks in self.results.hand_landmarks:
                        # Extract landmark pixel points
                        points = [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks]
                        # Draw connections
                        for start_idx, end_idx in HAND_CONNECTIONS:
                            if start_idx < len(points) and end_idx < len(points):
                                cv2.line(
                                    frame,
                                    points[start_idx],
                                    points[end_idx],
                                    (0, 255, 0),
                                    2,
                                    cv2.LINE_AA,
                                )
                        # Draw landmark keypoints
                        for pt in points:
                            cv2.circle(frame, pt, 5, (0, 0, 255), -1, cv2.LINE_AA)

        return frame

    def has_hand_detected(self) -> bool:
        """
        Checks whether at least one hand was detected in the most recent frame.

        Returns:
            bool: True if hand(s) detected, False otherwise.
        """
        return bool(self.hand_landmarks_list)

    def find_positions(
        self, frame: np.ndarray, hand_no: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Extracts 21 landmark positions for a specified hand index.

        Args:
            frame (np.ndarray): Video frame used to compute pixel coordinates.
            hand_no (int): Index of hand to extract (0 for first hand).

        Returns:
            List[Dict[str, Any]]: List of dictionaries per landmark containing:
                - id (int): Landmark ID (0..20)
                - cx (int): Pixel X coordinate
                - cy (int): Pixel Y coordinate
                - cz (float): Relative Z depth coordinate
                - x_norm (float): Normalized X (0.0 to 1.0)
                - y_norm (float): Normalized Y (0.0 to 1.0)
        """
        landmark_list: List[Dict[str, Any]] = []

        if not self.has_hand_detected():
            return landmark_list

        if hand_no >= len(self.hand_landmarks_list):
            return landmark_list

        height, width, _ = frame.shape
        target_hand = self.hand_landmarks_list[hand_no]

        # Landmark points list (either NormalizedLandmarkList or list of NormalizedLandmark)
        landmarks = target_hand.landmark if hasattr(target_hand, "landmark") else target_hand

        for lm_id, lm in enumerate(landmarks):
            cx, cy = int(lm.x * width), int(lm.y * height)
            landmark_list.append(
                {
                    "id": lm_id,
                    "cx": cx,
                    "cy": cy,
                    "cz": getattr(lm, "z", 0.0),
                    "x_norm": lm.x,
                    "y_norm": lm.y,
                }
            )

        return landmark_list

    def close(self) -> None:
        """
        Cleanly releases MediaPipe resources.
        """
        if self.hands_solution is not None:
            try:
                self.hands_solution.close()
                logger.info("MediaPipe hands_solution resources closed.")
            except Exception as e:
                logger.warning(f"Error closing hands_solution: {e}")
            finally:
                self.hands_solution = None

        if self.landmarker is not None:
            try:
                self.landmarker.close()
                logger.info("MediaPipe HandLandmarker resources closed.")
            except Exception as e:
                logger.warning(f"Error closing HandLandmarker: {e}")
            finally:
                self.landmarker = None
