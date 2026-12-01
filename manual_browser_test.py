"""
Manual action testing script for Part 21 — Controlled Browser Automation.
REAL ACTION TEST — THIS SCRIPT WILL LAUNCH REAL WEB BROWSERS ON YOUR COMPUTER USING PLAYWRIGHT.
Do NOT include this file in automated unit test runs.
"""

import sys
import time
from browser.browser_controller import BrowserController
from browser.browser_registry import BrowserRegistry


def run_manual_test() -> None:
    print("=" * 80)
    print("WARNING: REAL BROWSER AUTOMATION ACTION TEST")
    print("This script will launch a real web browser on your computer using Playwright.")
    print("Press Ctrl+C within 5 seconds to abort...")
    print("=" * 80)

    for countdown in range(5, 0, -1):
        print(f"Starting real browser action test in {countdown} seconds...")
        time.sleep(1)

    registry = BrowserRegistry(populate_defaults=True)
    # Enable real actions with visible browser window
    controller = BrowserController(
        registry=registry,
        config={"enabled": True, "real_actions_enabled": True, "headless": False, "default_browser": "Chrome"},
    )

    print("\n[Real Test 1] Launching Chrome...")
    res_open = controller.open_browser("Chrome")
    print(f"Result: success={res_open.success}, message='{res_open.message}'")

    print("\n[Real Test 2] Searching for 'Python Playwright'...")
    res_search = controller.search("Python Playwright")
    print(f"Result: success={res_search.success}, url='{res_search.url}'")
    time.sleep(2)

    print("\n[Real Test 3] Navigating to 'https://example.com'...")
    res_nav = controller.navigate("https://example.com")
    print(f"Result: success={res_nav.success}, url='{res_nav.url}'")
    time.sleep(2)

    print("\n[Real Test 4] Navigating Back...")
    res_back = controller.back()
    print(f"Result: success={res_back.success}, url='{res_back.url}'")
    time.sleep(2)

    print("\n[Real Test 5] Navigating Forward...")
    res_fwd = controller.forward()
    print(f"Result: success={res_fwd.success}, url='{res_fwd.url}'")
    time.sleep(2)

    print("\n[Real Test 6] Refreshing Page...")
    res_ref = controller.refresh()
    print(f"Result: success={res_ref.success}, url='{res_ref.url}'")
    time.sleep(2)

    print("\n[Real Test 7] Opening New Tab ('https://example.org')...")
    res_tab = controller.new_tab("https://example.org")
    print(f"Result: success={res_tab.success}, url='{res_tab.url}'")
    time.sleep(2)

    print("\n[Real Test 8] Closing Tab...")
    res_close_t = controller.close_tab()
    print(f"Result: success={res_close_t.success}, url='{res_close_t.url}'")
    time.sleep(2)

    print("\n[Real Test 9] Closing Browser Session...")
    res_close_b = controller.close_browser()
    print(f"Result: success={res_close_b.success}, message='{res_close_b.message}'")

    print("\n" + "=" * 80)
    print("REAL BROWSER AUTOMATION TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    run_manual_test()
