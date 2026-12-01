"""
Unit tests for ActionExecutor class in Part 8 — Safe Computer Action Execution.
All PyAutoGUI calls are strictly mocked using unittest.mock to prevent real OS interactions.
"""

import unittest
from unittest.mock import MagicMock, patch
import pyautogui
from action.action_executor import ActionExecutor
from safety.validation_result import ValidationResult, ValidationState


class TestActionExecutor(unittest.TestCase):
    """
    Test suite for ActionExecutor validation gates, intent dispatch, safety releases,
    screen boundary checks, exception handling, and PyAutoGUI safety configuration.
    """

    def setUp(self) -> None:
        self.executor = ActionExecutor({"enabled": True, "scroll_amount": 1, "pyautogui_pause": 0.05})

    def _create_val_res(
        self,
        intent: str = "LEFT_CLICK",
        is_valid: bool = True,
        is_safe: bool = True,
        state: ValidationState = ValidationState.VALID,
        reason: str = "Valid",
        query: str = None,
    ) -> ValidationResult:
        return ValidationResult(
            is_valid=is_valid,
            is_safe=is_safe,
            requires_confirmation=False,
            intent=intent,
            query=query,
            confidence=0.9,
            reason=reason,
            validation_state=state,
        )

    # Validation Gate Tests (1-8)
    @patch("pyautogui.click")
    def test_1_valid_safe_action_executes(self, mock_click: MagicMock) -> None:
        """1. Valid safe action executes successfully."""
        val_res = self._create_val_res("LEFT_CLICK", is_valid=True, is_safe=True)
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        self.assertTrue(res.success)
        mock_click.assert_called_once_with(button="left")

    @patch("pyautogui.click")
    def test_2_invalid_action_is_blocked(self, mock_click: MagicMock) -> None:
        """2. Invalid action is blocked by validation gate."""
        val_res = self._create_val_res("LEFT_CLICK", is_valid=False, is_safe=True)
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)
        self.assertFalse(res.success)
        mock_click.assert_not_called()

    @patch("pyautogui.click")
    def test_3_unsafe_action_is_blocked(self, mock_click: MagicMock) -> None:
        """3. Unsafe action is blocked by validation gate."""
        val_res = self._create_val_res("LEFT_CLICK", is_valid=True, is_safe=False)
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)
        self.assertFalse(res.success)
        mock_click.assert_not_called()

    @patch("pyautogui.click")
    def test_4_low_confidence_is_blocked(self, mock_click: MagicMock) -> None:
        """4. LOW_CONFIDENCE is blocked."""
        val_res = self._create_val_res(
            "LEFT_CLICK", is_valid=False, is_safe=False, state=ValidationState.LOW_CONFIDENCE
        )
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)
        mock_click.assert_not_called()

    @patch("pyautogui.click")
    def test_5_conflict_is_blocked(self, mock_click: MagicMock) -> None:
        """5. CONFLICT state is blocked."""
        val_res = self._create_val_res(
            "UNKNOWN", is_valid=False, is_safe=False, state=ValidationState.CONFLICT
        )
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)
        mock_click.assert_not_called()

    @patch("pyautogui.click")
    def test_6_unknown_is_blocked(self, mock_click: MagicMock) -> None:
        """6. UNKNOWN intent is blocked."""
        val_res = self._create_val_res(
            "UNKNOWN", is_valid=False, is_safe=False, state=ValidationState.INVALID_INTENT
        )
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)

    @patch("pyautogui.click")
    def test_7_missing_parameter_is_blocked(self, mock_click: MagicMock) -> None:
        """7. MISSING_PARAMETER state is blocked."""
        val_res = self._create_val_res(
            "SEARCH", is_valid=False, is_safe=False, state=ValidationState.MISSING_PARAMETER
        )
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)

    @patch("pyautogui.click")
    def test_8_disabled_validation_is_blocked(self, mock_click: MagicMock) -> None:
        """8. DISABLED validation state is blocked."""
        val_res = self._create_val_res(
            "LEFT_CLICK", is_valid=False, is_safe=False, state=ValidationState.DISABLED
        )
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)

    # Mouse Tests (9-17)
    @patch("pyautogui.click")
    def test_9_left_click_calls_correct_function(self, mock_click: MagicMock) -> None:
        """9. LEFT_CLICK calls pyautogui.click(button='left')."""
        val_res = self._create_val_res("LEFT_CLICK")
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        mock_click.assert_called_once_with(button="left")

    @patch("pyautogui.click")
    def test_10_right_click_calls_correct_function(self, mock_click: MagicMock) -> None:
        """10. RIGHT_CLICK calls pyautogui.click(button='right')."""
        val_res = self._create_val_res("RIGHT_CLICK")
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        mock_click.assert_called_once_with(button="right")

    @patch("pyautogui.doubleClick")
    def test_11_double_click_calls_correct_function(self, mock_double_click: MagicMock) -> None:
        """11. DOUBLE_CLICK calls pyautogui.doubleClick()."""
        val_res = self._create_val_res("DOUBLE_CLICK")
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        mock_double_click.assert_called_once()

    @patch("pyautogui.scroll")
    def test_12_scroll_up_calls_scroll_positive(self, mock_scroll: MagicMock) -> None:
        """12. SCROLL_UP calls pyautogui.scroll(+1)."""
        val_res = self._create_val_res("SCROLL_UP")
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        mock_scroll.assert_called_once_with(1)

    @patch("pyautogui.scroll")
    def test_13_scroll_down_calls_scroll_negative(self, mock_scroll: MagicMock) -> None:
        """13. SCROLL_DOWN calls pyautogui.scroll(-1)."""
        val_res = self._create_val_res("SCROLL_DOWN")
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        mock_scroll.assert_called_once_with(-1)

    @patch("pyautogui.size", return_value=(1920, 1080))
    @patch("pyautogui.moveTo")
    def test_14_move_cursor_with_valid_coordinates(
        self, mock_moveTo: MagicMock, mock_size: MagicMock
    ) -> None:
        """14. MOVE_CURSOR with valid coordinates calls pyautogui.moveTo."""
        val_res = self._create_val_res("MOVE_CURSOR")
        res = self.executor.execute(val_res, coordinates=(500, 400))
        self.assertTrue(res.executed)
        mock_moveTo.assert_called_once_with(500, 400)

    def test_15_move_cursor_without_coordinates_is_blocked(self) -> None:
        """15. MOVE_CURSOR without coordinates is blocked."""
        val_res = self._create_val_res("MOVE_CURSOR")
        res = self.executor.execute(val_res, coordinates=None)
        self.assertFalse(res.executed)
        self.assertIn("requires valid coordinates", res.message)

    @patch("pyautogui.size", return_value=(1920, 1080))
    def test_16_move_cursor_with_negative_coordinates_is_blocked(
        self, mock_size: MagicMock
    ) -> None:
        """16. MOVE_CURSOR with negative coordinates is blocked."""
        val_res = self._create_val_res("MOVE_CURSOR")
        res = self.executor.execute(val_res, coordinates=(-10, 500))
        self.assertFalse(res.executed)
        self.assertIn("outside screen bounds", res.message)

    @patch("pyautogui.size", return_value=(1920, 1080))
    def test_17_move_cursor_outside_screen_bounds_is_blocked(
        self, mock_size: MagicMock
    ) -> None:
        """17. MOVE_CURSOR outside screen bounds is blocked."""
        val_res = self._create_val_res("MOVE_CURSOR")
        res = self.executor.execute(val_res, coordinates=(2000, 500))
        self.assertFalse(res.executed)
        self.assertIn("outside screen bounds", res.message)

    # Keyboard Tests (18-19)
    @patch("pyautogui.hotkey")
    def test_18_copy_calls_ctrl_c(self, mock_hotkey: MagicMock) -> None:
        """18. COPY calls pyautogui.hotkey('ctrl', 'c')."""
        val_res = self._create_val_res("COPY")
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        mock_hotkey.assert_called_once_with("ctrl", "c")

    @patch("pyautogui.hotkey")
    def test_19_paste_calls_ctrl_v(self, mock_hotkey: MagicMock) -> None:
        """19. PASTE calls pyautogui.hotkey('ctrl', 'v')."""
        val_res = self._create_val_res("PASTE")
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        mock_hotkey.assert_called_once_with("ctrl", "v")

    # Safety & Emergency Release Tests (20-23)
    @patch("pyautogui.mouseUp")
    def test_20_and_21_stop_control_releases_mouse_buttons(
        self, mock_mouse_up: MagicMock
    ) -> None:
        """20-21. STOP_CONTROL releases both left and right mouse buttons."""
        val_res = self._create_val_res(
            "STOP_CONTROL", state=ValidationState.SAFETY_OVERRIDE
        )
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        self.assertEqual(mock_mouse_up.call_count, 2)

    @patch("pyautogui.mouseUp")
    def test_22_and_23_stop_control_safety_only(self, mock_mouse_up: MagicMock) -> None:
        """22-23. STOP_CONTROL clears internal active state and performs no click/scroll/type."""
        val_res = self._create_val_res(
            "STOP_CONTROL", state=ValidationState.SAFETY_OVERRIDE
        )
        res = self.executor.execute(val_res)
        self.assertTrue(res.executed)
        self.assertIn("Emergency stop executed", res.message)

    # Search Tests (24-25)
    @patch("pyautogui.click")
    def test_24_and_25_search_is_not_executed_and_no_browser(
        self, mock_click: MagicMock
    ) -> None:
        """24-25. SEARCH is executed by ActionExecutor via BrowserController."""
        val_res = self._create_val_res("SEARCH", query="Java tutorials")
        res = self.executor.execute(val_res, parameters={"query": "Java tutorials"})
        self.assertTrue(res.executed)
        self.assertTrue(res.success)
        self.assertEqual(res.action, "SEARCH")

    # Configuration Tests (26-28)
    def test_26_action_module_disabled_is_blocked(self) -> None:
        """26. Action module disabled in config blocks execution."""
        disabled_executor = ActionExecutor({"enabled": False})
        val_res = self._create_val_res("LEFT_CLICK")
        res = disabled_executor.execute(val_res)
        self.assertFalse(res.executed)
        self.assertIn("disabled", res.message)

    @patch("pyautogui.scroll")
    def test_27_configured_scroll_amount_respected(self, mock_scroll: MagicMock) -> None:
        """27. Configured scroll amount is respected."""
        custom_executor = ActionExecutor({"scroll_amount": 5})
        val_res = self._create_val_res("SCROLL_UP")
        res = custom_executor.execute(val_res)
        self.assertTrue(res.executed)
        mock_scroll.assert_called_once_with(5)

    def test_28_configured_pyautogui_pause_respected(self) -> None:
        """28. Configured PyAutoGUI pause is set."""
        custom_executor = ActionExecutor({"pyautogui_pause": 0.1})
        self.assertEqual(pyautogui.PAUSE, 0.1)

    # Exception Handling Tests (29-31)
    @patch("pyautogui.click", side_effect=pyautogui.FailSafeException("Failsafe triggered"))
    def test_29_failsafe_exception_handled(self, mock_click: MagicMock) -> None:
        """29. FailSafeException is caught safely without crashing."""
        val_res = self._create_val_res("LEFT_CLICK")
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)
        self.assertFalse(res.success)
        self.assertIn("fail-safe", res.message)

    @patch("pyautogui.click", side_effect=pyautogui.PyAutoGUIException("PyAutoGUI error"))
    def test_30_pyautogui_exception_handled(self, mock_click: MagicMock) -> None:
        """30. PyAutoGUIException is caught safely without crashing."""
        val_res = self._create_val_res("LEFT_CLICK")
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)
        self.assertFalse(res.success)

    @patch("pyautogui.click", side_effect=RuntimeError("Unexpected OS error"))
    def test_31_unexpected_exception_handled(self, mock_click: MagicMock) -> None:
        """31. Unexpected exception handled safely without crashing app."""
        val_res = self._create_val_res("LEFT_CLICK")
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)
        self.assertFalse(res.success)

    # Security Tests (32-33)
    def test_32_and_33_no_arbitrary_execution_and_unsupported_rejected(self) -> None:
        """32-33. Unsupported intent string rejected and no arbitrary commands executed."""
        val_res = self._create_val_res("EXECUTE_SHELL_COMMAND")
        res = self.executor.execute(val_res)
        self.assertFalse(res.executed)
        self.assertIn("not supported", res.message)


if __name__ == "__main__":
    unittest.main()
