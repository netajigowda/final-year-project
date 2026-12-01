"""
Demo script for Part 8 — Safe Computer Action Execution.
Demonstrates ActionExecutor dispatch using PyAutoGUI mocks.
REAL COMPUTER ACTIONS ARE DISABLED DURING DEMO MODE.
"""

from unittest.mock import patch
from action.action_executor import ActionExecutor
from safety.validation_result import ValidationResult, ValidationState


def main() -> None:
    """
    Demonstrate Part 8 ActionExecutor across 10 key scenarios with mocked PyAutoGUI calls.
    """
    print("=" * 70)
    print("PART 8 — SAFE COMPUTER ACTION EXECUTION DEMO")
    print("DEMO MODE — REAL COMPUTER ACTIONS DISABLED")
    print("=" * 70)

    # Mock all PyAutoGUI interaction functions for safe demo execution
    with patch("pyautogui.click"), \
         patch("pyautogui.doubleClick"), \
         patch("pyautogui.scroll"), \
         patch("pyautogui.hotkey"), \
         patch("pyautogui.moveTo"), \
         patch("pyautogui.mouseUp"), \
         patch("pyautogui.size", return_value=(1920, 1080)):

        executor = ActionExecutor()

        scenarios = [
            (
                "1. LEFT_CLICK",
                ValidationResult(True, True, False, "LEFT_CLICK", confidence=0.9, validation_state=ValidationState.VALID),
            ),
            (
                "2. RIGHT_CLICK",
                ValidationResult(True, True, False, "RIGHT_CLICK", confidence=0.9, validation_state=ValidationState.VALID),
            ),
            (
                "3. DOUBLE_CLICK",
                ValidationResult(True, True, False, "DOUBLE_CLICK", confidence=0.9, validation_state=ValidationState.VALID),
            ),
            (
                "4. SCROLL_UP",
                ValidationResult(True, True, False, "SCROLL_UP", confidence=0.9, validation_state=ValidationState.VALID),
            ),
            (
                "5. COPY",
                ValidationResult(True, True, False, "COPY", confidence=0.9, validation_state=ValidationState.VALID),
            ),
            (
                "6. PASTE",
                ValidationResult(True, True, False, "PASTE", confidence=0.9, validation_state=ValidationState.VALID),
            ),
            (
                "7. LOW_CONFIDENCE (Blocked)",
                ValidationResult(False, False, False, "LEFT_CLICK", confidence=0.4, reason="Confidence low", validation_state=ValidationState.LOW_CONFIDENCE),
            ),
            (
                "8. CONFLICT (Blocked)",
                ValidationResult(False, False, False, "UNKNOWN", confidence=0.0, reason="Multimodal conflict", validation_state=ValidationState.CONFLICT),
            ),
            (
                "9. SEARCH (Not Executable)",
                ValidationResult(True, True, False, "SEARCH", query="Java tutorials", confidence=0.9, validation_state=ValidationState.VALID),
            ),
            (
                "10. STOP_CONTROL (Emergency Release)",
                ValidationResult(True, True, False, "STOP_CONTROL", confidence=0.5, validation_state=ValidationState.SAFETY_OVERRIDE),
            ),
        ]

        for label, val_res in scenarios:
            act_res = executor.execute(val_res)
            print(f"\nScenario: {label}")
            print(f"  Input Intent: {val_res.intent}")
            print(f"  Is Valid?   : {val_res.is_valid}")
            print(f"  Executed?   : {act_res.executed}")
            print(f"  Success?    : {act_res.success}")
            print(f"  Action      : {act_res.action}")
            print(f"  Message     : {act_res.message}")

    print("\n" + "=" * 70)
    print("DEMO COMPLETE — REAL COMPUTER ACTIONS WERE SAFELY MOCKED")
    print("=" * 70)


if __name__ == "__main__":
    main()
