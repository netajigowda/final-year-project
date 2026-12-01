"""
Manual action testing script for Part 20 — Application Control.
REAL ACTION TEST — THIS SCRIPT WILL LAUNCH REAL DESKTOP APPLICATIONS ON YOUR COMPUTER.
Do NOT include this file in automated unit test runs.
"""

import sys
import time
from application.application_controller import ApplicationController
from application.application_registry import ApplicationRegistry


def run_manual_test() -> None:
    print("=" * 80)
    print("WARNING: REAL ACTION APPLICATION CONTROL TEST")
    print("This script will attempt to launch real desktop applications on your system.")
    print("Press Ctrl+C within 5 seconds to abort...")
    print("=" * 80)

    for countdown in range(5, 0, -1):
        print(f"Starting real action test in {countdown} seconds...")
        time.sleep(1)

    registry = ApplicationRegistry(populate_defaults=True)
    # Enable real actions
    controller = ApplicationController(
        registry=registry,
        config={"enabled": True, "real_actions_enabled": True},
    )

    print("\n[Real Test 1] Attempting to open Calculator...")
    res_calc = controller.open_application("calc")
    print(f"Result: success={res_calc.success}, executed={res_calc.executed}, message='{res_calc.message}'")

    print("\n[Real Test 2] Waiting 3 seconds before closing Calculator...")
    time.sleep(3)

    print("\n[Real Test 3] Attempting to close Calculator...")
    res_close = controller.close_application("calc")
    print(f"Result: success={res_close.success}, executed={res_close.executed}, message='{res_close.message}'")

    print("\n" + "=" * 80)
    print("REAL APPLICATION ACTION TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    run_manual_test()
