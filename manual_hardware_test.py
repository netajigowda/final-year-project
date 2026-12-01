"""
Manual Hardware Test Script for Part 10 — Real-Time Hardware Integration.
WARNING: THIS TEST CAN PERFORMS REAL COMPUTER CONTROL ACTIONS VIA PYAUTOGUI.
Requires explicit terminal confirmation ('ENABLE') before enabling real OS control.
"""

import sys
import time
from runtime.realtime_controller import RealtimeController
from utils.logger import logger


def main() -> None:
    """
    Run manual hardware test for real-time webcam and microphone integration.
    """
    print("=" * 75)
    print("WARNING: REAL HARDWARE INTEGRATION TEST")
    print("Computer actions may occur if enabled.")
    print("Keep important applications closed.")
    print("Use ESC for emergency stop.")
    print("=" * 75)

    print("\nSelect Mode:")
    print("1. Safe Observation Mode (Webcam + Mic + Recognition ONLY, No computer control)")
    print("2. Real Action Mode (FULL COMPUTER CONTROL)")
    choice = input("Enter choice (1 or 2, default 1): ").strip()

    enable_real_actions = False
    if choice == "2":
        confirm = input("\nType 'ENABLE' to confirm enabling real computer actions: ").strip()
        if confirm == "ENABLE":
            enable_real_actions = True
            print("\n>>> REAL COMPUTER ACTIONS ENABLED <<<")
        else:
            print("\nConfirmation failed. Starting in Safe Observation Mode.")
    else:
        print("\nStarting in Safe Observation Mode.")

    print("\nStarting in 3 seconds...")
    for i in range(3, 0, -1):
        print(f"{i}...")
        time.sleep(1)

    controller = RealtimeController()
    controller.toggle_real_actions(enable_real_actions)

    try:
        controller.run()
    except KeyboardInterrupt:
        logger.info("Manual hardware test interrupted by user.")
    finally:
        controller.cleanup()
        print("\nManual hardware test finished.")


if __name__ == "__main__":
    main()
