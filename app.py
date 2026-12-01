"""
Main Application Entry Point for Part 10 — Real-Time Hardware Integration.
Launches RealtimeController in Safe Observation Mode by default (real actions disabled).
Press 'A' during runtime to toggle real computer action control.
Press 'ESC' for Emergency Stop.
"""

import sys
from runtime.realtime_controller import RealtimeController
from utils.logger import logger


def main() -> None:
    """
    Main entry point for starting the Multimodal Computer Control application.
    """
    print("=" * 75)
    print("INTELLIGENT MULTIMODAL COMPUTER CONTROL SYSTEM")
    print("PART 10 — REAL-TIME HARDWARE APPLICATION")
    print("=" * 75)
    print("DEFAULT MODE: SAFE OBSERVATION MODE (REAL COMPUTER ACTIONS DISABLED)")
    print("Press 'A' on the video window to toggle Real Computer Actions ON/OFF.")
    print("Press 'ESC' on the video window for EMERGENCY STOP.")
    print("Press 'Q' on the video window to Quit.")
    print("=" * 75)

    controller = RealtimeController()
    try:
        controller.run()
    except KeyboardInterrupt:
        logger.info("Application terminated by KeyboardInterrupt.")
    except Exception as e:
        logger.error(f"Application error: {e}")
    finally:
        controller.cleanup()
        print("\nApplication shut down safely.")


if __name__ == "__main__":
    main()
