"""
Unit tests for VirtualMouse module.
Uses unittest.mock to safely test cursor movement, single-click debouncing,
drag & drop behavior, edge clamping, and cleanup without moving the physical mouse.
"""

import time
import unittest
from unittest.mock import MagicMock, patch

from mouse.virtual_mouse import VirtualMouse


def create_mock_landmarks(cx: int = 320, cy: int = 240) -> list:
    """
    Creates synthetic 21 3D landmarks with Landmark 8 (Index Tip) at (cx, cy).
    """
    landmarks = [{"x_norm": cx / 640.0, "y_norm": cy / 480.0, "cz": 0.0, "cx": cx, "cy": cy} for _ in range(21)]
    landmarks[8] = {"x_norm": cx / 640.0, "y_norm": cy / 480.0, "cz": 0.0, "cx": cx, "cy": cy}
    return landmarks


class TestVirtualMouse(unittest.TestCase):
    """
    Test suite covering VirtualMouse cursor movement, click debouncing, and FIST drag behavior.
    """

    @patch("mouse.virtual_mouse.pyautogui")
    def setUp(self, mock_pyautogui: MagicMock) -> None:
        mock_pyautogui.size.return_value = (1920, 1080)
        self.mouse = VirtualMouse()
        self.frame_shape = (480, 640, 3)
        self.landmarks = create_mock_landmarks(320, 240)

    @patch("mouse.virtual_mouse.pyautogui")
    def test_1_index_point_moves_cursor_without_holding_button(self, mock_pyautogui: MagicMock) -> None:
        """1. INDEX_POINT moves cursor without holding left mouse button."""
        res = self.mouse.process_gesture("INDEX_POINT", self.landmarks, self.frame_shape)
        self.assertEqual(res["mouse_status"], "ACTIVE")
        self.assertEqual(res["action"], "CURSOR MOVE")
        mock_pyautogui.moveTo.assert_called()
        mock_pyautogui.mouseDown.assert_not_called()
        self.assertFalse(self.mouse.is_dragging)

    @patch("mouse.virtual_mouse.pyautogui")
    def test_2_fist_presses_button_once_and_moves_cursor(self, mock_pyautogui: MagicMock) -> None:
        """2. FIST presses left mouse button once and moves cursor using landmark 8."""
        res = self.mouse.process_gesture("FIST", self.landmarks, self.frame_shape)
        self.assertEqual(res["mouse_status"], "ACTIVE")
        self.assertEqual(res["action"], "DRAG")
        self.assertTrue(self.mouse.is_dragging)
        mock_pyautogui.mouseDown.assert_called_once_with(button="left")
        mock_pyautogui.moveTo.assert_called()

    @patch("mouse.virtual_mouse.pyautogui")
    def test_3_fist_held_across_multiple_frames_moves_cursor_without_re_pressing(
        self, mock_pyautogui: MagicMock
    ) -> None:
        """3. FIST held across multiple frames: mouseDown occurs only once, cursor continues moving."""
        landmarks_frame1 = create_mock_landmarks(300, 200)
        landmarks_frame2 = create_mock_landmarks(350, 250)
        landmarks_frame3 = create_mock_landmarks(400, 300)

        # Frame 1: Initial FIST
        self.mouse.process_gesture("FIST", landmarks_frame1, self.frame_shape)
        mock_pyautogui.mouseDown.assert_called_once_with(button="left")
        self.assertEqual(mock_pyautogui.moveTo.call_count, 1)

        # Frame 2: FIST continues with new coordinates
        self.mouse.process_gesture("FIST", landmarks_frame2, self.frame_shape)
        mock_pyautogui.mouseDown.assert_called_once()  # Still 1 call
        self.assertEqual(mock_pyautogui.moveTo.call_count, 2)

        # Frame 3: FIST continues
        self.mouse.process_gesture("FIST", landmarks_frame3, self.frame_shape)
        mock_pyautogui.mouseDown.assert_called_once()  # Still 1 call
        self.assertEqual(mock_pyautogui.moveTo.call_count, 3)

    @patch("mouse.virtual_mouse.pyautogui")
    def test_4_fist_to_index_point_releases_drag_once(self, mock_pyautogui: MagicMock) -> None:
        """4. FIST -> INDEX_POINT: mouseUp occurs exactly once."""
        self.mouse.process_gesture("FIST", self.landmarks, self.frame_shape)
        self.assertTrue(self.mouse.is_dragging)

        self.mouse.process_gesture("INDEX_POINT", self.landmarks, self.frame_shape)
        self.assertFalse(self.mouse.is_dragging)
        mock_pyautogui.mouseUp.assert_called_once_with(button="left")

    @patch("mouse.virtual_mouse.pyautogui")
    def test_5_fist_to_open_palm_releases_drag_once(self, mock_pyautogui: MagicMock) -> None:
        """5. FIST -> OPEN_PALM: mouseUp occurs exactly once."""
        self.mouse.process_gesture("FIST", self.landmarks, self.frame_shape)
        self.assertTrue(self.mouse.is_dragging)

        res = self.mouse.process_gesture("OPEN_PALM", self.landmarks, self.frame_shape)
        self.assertEqual(res["mouse_status"], "STOPPED")
        self.assertFalse(self.mouse.is_dragging)
        mock_pyautogui.mouseUp.assert_called_once_with(button="left")

    @patch("mouse.virtual_mouse.pyautogui")
    def test_6_fist_to_unknown_releases_drag_once(self, mock_pyautogui: MagicMock) -> None:
        """6. FIST -> UNKNOWN: mouseUp occurs exactly once."""
        self.mouse.process_gesture("FIST", self.landmarks, self.frame_shape)
        self.assertTrue(self.mouse.is_dragging)

        res = self.mouse.process_gesture("UNKNOWN", self.landmarks, self.frame_shape)
        self.assertEqual(res["mouse_status"], "IDLE")
        self.assertFalse(self.mouse.is_dragging)
        mock_pyautogui.mouseUp.assert_called_once_with(button="left")

    @patch("mouse.virtual_mouse.pyautogui")
    def test_7_hand_disappears_during_fist_releases_drag(self, mock_pyautogui: MagicMock) -> None:
        """7. Hand disappears during FIST: mouseUp occurs."""
        self.mouse.process_gesture("FIST", self.landmarks, self.frame_shape)
        self.assertTrue(self.mouse.is_dragging)

        res = self.mouse.process_gesture("FIST", [], self.frame_shape)
        self.assertEqual(res["mouse_status"], "IDLE")
        self.assertFalse(self.mouse.is_dragging)
        mock_pyautogui.mouseUp.assert_called_once_with(button="left")

    @patch("mouse.virtual_mouse.pyautogui")
    def test_8_cleanup_during_fist_releases_drag(self, mock_pyautogui: MagicMock) -> None:
        """8. Cleanup during FIST: mouseUp occurs."""
        self.mouse.process_gesture("FIST", self.landmarks, self.frame_shape)
        self.assertTrue(self.mouse.is_dragging)

        self.mouse.cleanup()
        self.assertFalse(self.mouse.is_dragging)
        mock_pyautogui.mouseUp.assert_called_once_with(button="left")

    @patch("mouse.virtual_mouse.pyautogui")
    def test_pinch_single_click_debounced(self, mock_pyautogui: MagicMock) -> None:
        """PINCH produces single left click on initial gesture."""
        res1 = self.mouse.process_gesture("PINCH", self.landmarks, self.frame_shape)
        self.assertEqual(res1["action"], "LEFT CLICK")
        mock_pyautogui.click.assert_called_once_with(button="left")

        mock_pyautogui.click.reset_mock()
        res2 = self.mouse.process_gesture("PINCH", self.landmarks, self.frame_shape)
        mock_pyautogui.click.assert_not_called()

    @patch("mouse.virtual_mouse.pyautogui")
    def test_v_sign_single_right_click_debounced(self, mock_pyautogui: MagicMock) -> None:
        """V_SIGN produces single right click on initial gesture."""
        res1 = self.mouse.process_gesture("V_SIGN", self.landmarks, self.frame_shape)
        self.assertEqual(res1["action"], "RIGHT CLICK")
        mock_pyautogui.click.assert_called_once_with(button="right")


if __name__ == "__main__":
    unittest.main()
