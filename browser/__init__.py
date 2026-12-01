"""
JARVIS Controlled Browser Automation Package (Part 21).
Provides approved browser definitions, registry, structured results, and Playwright session controller.
"""

from browser.browser_controller import BrowserController, validate_and_normalize_url
from browser.browser_definition import BrowserDefinition
from browser.browser_registry import BrowserRegistry
from browser.browser_result import BrowserResult

__all__ = [
    "BrowserDefinition",
    "BrowserRegistry",
    "BrowserResult",
    "BrowserController",
    "validate_and_normalize_url",
]
