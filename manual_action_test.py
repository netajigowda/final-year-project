"""
Manual testing script for Part 8 — Safe Computer Action Execution.
WARNING: THIS SCRIPT WILL CONTROL YOUR REAL COMPUTER MOUSE AND KEYBOARD.
Do NOT include this file in automated test runs.
"""

import sys
import time
from action.action_executor import ActionExecutor
from safety.validation_result import ValidationResult, ValidationState


def run_manual_test() -> None:
    """
    Run optional interactive manual test performing real PyAutoGUI computer control actions.
    """
    print("=" * 70)
    print("WARNING: MANUAL COMPUTER ACTION EXECUTION TEST")
    print("This test will control your real mouse/keyboard.")
    print("Move the mouse to a safe location.")
    print("Press Ctrl+C to abort if necessary.")
    print("=" * 70)

    for countdown in range(3, 0, -1):
        print(f"Starting manual test in {countdown} seconds...")
        time.sleep(1)

    executor = ActionExecutor()

    # 1. Test Left Click
    print("\n[Manual Test] Executing valid LEFT_CLICK...")
    val_left = ValidationResult(True, True, False, "LEFT_CLICK", confidence=0.95, validation_state=ValidationState.VALID)
    res_left = executor.execute(val_left)
    print(f"Result: executed={res_left.executed}, success={res_left.success}, message='{res_left.message}'")

    # 2. Test Scroll Up
    print("\n[Manual Test] Executing valid SCROLL_UP...")
    val_scroll = ValidationResult(True, True, False, "SCROLL_UP", confidence=0.95, validation_state=ValidationState.VALID)
    res_scroll = executor.execute(val_scroll)
    print(f"Result: executed={res_scroll.executed}, success={res_scroll.success}, message='{res_scroll.message}'")

    # 3. Test Emergency STOP_CONTROL
    print("\n[Manual Test] Executing STOP_CONTROL emergency release...")
    val_stop = ValidationResult(True, True, False, "STOP_CONTROL", confidence=1.0, validation_state=ValidationState.SAFETY_OVERRIDE)
    res_stop = executor.execute(val_stop)
    print(f"Result: executed={res_stop.executed}, success={res_stop.success}, message='{res_stop.message}'")

    print("\n" + "=" * 70)
    print("MANUAL TEST COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    run_manual_test()
