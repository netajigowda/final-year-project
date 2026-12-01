"""
Virtual Mouse Module.

Converts recognized hand gestures and MediaPipe landmarks into OS mouse actions
(Cursor Movement, Single Left Click, Single Right Click, Drag & Drop, Emergency Stop).
Uses PyAutoGUI for mouse control with safety failsafes, exponential smoothing,
coordinate scaling with edge margins, click debouncing, and drag state protection.
"""

import time
from typing import Any, Dict, List, Optional, Tuple

import pyautogui
from utils.config_loader import load_config
from utils.logger import logger

# Configure PyAutoGUI defaults
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.0


class VirtualMouse:
    """
    VirtualMouse handles mapping of gesture state and landmark coordinates
    to safe physical mouse actions on the operating system.
    """

    def __init__(self, config_path: str = "config/config.json") -> None:
        """
        Initializes VirtualMouse with screen resolution and config settings.

        Args:
            config_path (str): Path to configuration JSON file.
        """
        self.config_path = config_path
        self.config = load_config(config_path)

        mouse_cfg = self.config.get("mouse", {})
        self.smoothing: float = float(mouse_cfg.get("cursor_smoothing", 0.65))
        self.edge_margin: int = int(mouse_cfg.get("edge_margin", 40))
        self.click_cooldown: float = float(mouse_cfg.get("click_cooldown", 0.35))
        self.enable_mouse_control: bool = bool(mouse_cfg.get("enable_mouse_control", True))

        # Dynamic screen resolution detection
        self.screen_width, self.screen_height = pyautogui.size()

        # State management variables
        self.prev_screen_x: Optional[float] = None
        self.prev_screen_y: Optional[float] = None

        self.is_dragging: bool = False
        self.left_click_active: bool = False
        self.right_click_active: bool = False

        self.last_left_click_time: float = 0.0
        self.last_right_click_time: float = 0.0

        logger.info(
            f"VirtualMouse initialized | Screen: {self.screen_width}x{self.screen_height}, "
            f"smoothing={self.smoothing}, margin={self.edge_margin}px, cooldown={self.click_cooldown}s"
        )

    def convert_coords(
        self, cx: float, cy: float, frame_w: int, frame_h: int
    ) -> Tuple[int, int]:
        """
        Converts camera frame pixel coordinates to screen coordinates
        applying edge margins and exponential cursor smoothing.

        Args:
            cx (float): X pixel coordinate in camera frame.
            cy (float): Y pixel coordinate in camera frame.
            frame_w (int): Camera frame width.
            frame_h (int): Camera frame height.

        Returns:
            Tuple[int, int]: Clamped (screen_x, screen_y) coordinates.
        """
        min_x = float(self.edge_margin)
        max_x = float(max(min_x + 1, frame_w - self.edge_margin))
        min_y = float(self.edge_margin)
        max_y = float(max(min_y + 1, frame_h - self.edge_margin))

        # Normalize coordinates within the margin-bounded region
        norm_x = (cx - min_x) / (max_x - min_x)
        norm_y = (cy - min_y) / (max_y - min_y)

        # Clamp normalized values between 0.0 and 1.0
        norm_x = max(0.0, min(1.0, norm_x))
        norm_y = max(0.0, min(1.0, norm_y))

        # Map to screen dimensions
        target_x = norm_x * self.screen_width
        target_y = norm_y * self.screen_height

        # Exponential Cursor Smoothing
        if self.prev_screen_x is None or self.prev_screen_y is None:
            smooth_x = target_x
            smooth_y = target_y
        else:
            smooth_x = (self.prev_screen_x * self.smoothing) + (
                target_x * (1.0 - self.smoothing)
            )
            smooth_y = (self.prev_screen_y * self.smoothing) + (
                target_y * (1.0 - self.smoothing)
            )

        self.prev_screen_x = smooth_x
        self.prev_screen_y = smooth_y

        # Clamp screen coordinates strictly within display boundaries
        final_x = int(max(0, min(self.screen_width - 1, smooth_x)))
        final_y = int(max(0, min(self.screen_height - 1, smooth_y)))

        return final_x, final_y

    def _release_drag_if_active(self) -> None:
        """
        Safely releases left mouse button if currently in a drag state.
        """
        if self.is_dragging:
            try:
                pyautogui.mouseUp(button="left")
                logger.info("Drag state released.")
            except Exception as e:
                logger.error(f"Error releasing mouse button: {e}")
            finally:
                self.is_dragging = False

    def process_gesture(
        self,
        gesture: str,
        landmark_list: List[Dict[str, Any]],
        frame_shape: Tuple[int, int, int],
    ) -> Dict[str, str]:
        """
        Executes appropriate OS mouse action based on recognized gesture.

        Args:
            gesture (str): Recognized gesture name (e.g. INDEX_POINT, PINCH, FIST, etc.)
            landmark_list (List[Dict[str, Any]]): Hand landmarks from HandDetector.
            frame_shape (Tuple[int, int, int]): (Height, Width, Channels) of camera frame.

        Returns:
            Dict[str, str]: Dict containing "mouse_status" and "action".
        """
        if not self.enable_mouse_control:
            self._release_drag_if_active()
            return {"mouse_status": "DISABLED", "action": "NONE"}

        if not landmark_list or len(landmark_list) < 21:
            self._release_drag_if_active()
            self.left_click_active = False
            self.right_click_active = False
            self.prev_screen_x = None
            self.prev_screen_y = None
            return {"mouse_status": "IDLE", "action": "NONE"}

        frame_h, frame_w = frame_shape[0], frame_shape[1]

        # Extract Index Finger Tip (Landmark ID 8) for cursor positioning
        index_tip = landmark_list[8]
        cx = float(index_tip.get("cx", index_tip.get("x_norm", 0.0) * frame_w))
        cy = float(index_tip.get("cy", index_tip.get("y_norm", 0.0) * frame_h))

        screen_x, screen_y = self.convert_coords(cx, cy, frame_w, frame_h)
        current_time = time.time()

        # 1. OPEN_PALM — Emergency Stop / Neutral
        if gesture == "OPEN_PALM":
            self._release_drag_if_active()
            self.left_click_active = False
            self.right_click_active = False
            self.prev_screen_x = None
            self.prev_screen_y = None
            return {"mouse_status": "STOPPED", "action": "NONE"}

        # 2. INDEX_POINT — Cursor Movement
        elif gesture == "INDEX_POINT":
            self._release_drag_if_active()
            self.left_click_active = False
            self.right_click_active = False

            pyautogui.moveTo(screen_x, screen_y)
            return {"mouse_status": "ACTIVE", "action": "CURSOR MOVE"}

        # 3. PINCH — Single Left Click (Debounced)
        elif gesture == "PINCH":
            self._release_drag_if_active()
            self.right_click_active = False

            if not self.left_click_active and (
                current_time - self.last_left_click_time >= self.click_cooldown
            ):
                pyautogui.click(button="left")
                self.last_left_click_time = current_time
                self.left_click_active = True
                logger.info("Virtual Mouse: Performed Single Left Click.")

            return {"mouse_status": "ACTIVE", "action": "LEFT CLICK"}

        # 4. V_SIGN — Single Right Click (Debounced)
        elif gesture == "V_SIGN":
            self._release_drag_if_active()
            self.left_click_active = False

            if not self.right_click_active and (
                current_time - self.last_right_click_time >= self.click_cooldown
            ):
                pyautogui.click(button="right")
                self.last_right_click_time = current_time
                self.right_click_active = True
                logger.info("Virtual Mouse: Performed Single Right Click.")

            return {"mouse_status": "ACTIVE", "action": "RIGHT CLICK"}

        # 5. FIST — Drag & Hold
        elif gesture == "FIST":
            self.left_click_active = False
            self.right_click_active = False

            if not self.is_dragging:
                pyautogui.mouseDown(button="left")
                self.is_dragging = True
                logger.info("Virtual Mouse: Drag Started (Mouse Down).")

            pyautogui.moveTo(screen_x, screen_y)
            return {"mouse_status": "ACTIVE", "action": "DRAG"}

        # 6. UNKNOWN or Unsupported Gesture — Idle Safety
        else:
            self._release_drag_if_active()
            self.left_click_active = False
            self.right_click_active = False
            return {"mouse_status": "IDLE", "action": "NONE"}

    def cleanup(self) -> None:
        """
        Releases any active mouse button and resets state upon application exit.
        """
        self._release_drag_if_active()
        self.prev_screen_x = None
        self.prev_screen_y = None
        logger.info("VirtualMouse cleanup completed.")
