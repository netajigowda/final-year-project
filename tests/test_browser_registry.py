"""
Unit tests for BrowserRegistry (Part 21).
"""

import unittest
from browser.browser_definition import BrowserDefinition
from browser.browser_registry import BrowserRegistry


class TestBrowserRegistry(unittest.TestCase):
    """
    Test suite for BrowserRegistry registration, alias resolution, defaults, and removal.
    """

    def setUp(self):
        self.registry = BrowserRegistry(populate_defaults=True)

    def test_1_default_browsers_populated(self):
        enabled = self.registry.list_enabled()
        names = [b.name for b in enabled]
        self.assertIn("Chrome", names)
        self.assertIn("Edge", names)
        self.assertIn("Firefox", names)

    def test_2_resolve_chrome(self):
        b1 = self.registry.resolve("chrome")
        b2 = self.registry.resolve("google chrome")
        b3 = self.registry.resolve("Chrome")
        self.assertIsNotNone(b1)
        self.assertEqual(b1.name, "Chrome")
        self.assertEqual(b1, b2)
        self.assertEqual(b1, b3)

    def test_3_resolve_edge(self):
        b1 = self.registry.resolve("edge")
        b2 = self.registry.resolve("microsoft edge")
        self.assertIsNotNone(b1)
        self.assertEqual(b1.name, "Edge")
        self.assertEqual(b1, b2)

    def test_4_resolve_firefox(self):
        b = self.registry.resolve("firefox")
        self.assertIsNotNone(b)
        self.assertEqual(b.name, "Firefox")

    def test_5_resolve_unknown_browser(self):
        b = self.registry.resolve("secret browser")
        self.assertIsNone(b)
        self.assertFalse(self.registry.is_allowed("secret browser"))

    def test_6_duplicate_alias_registration_raises(self):
        custom_b = BrowserDefinition(
            name="CustomBrowser",
            browser_type="chromium",
            aliases=["chrome"],  # Collides with Chrome
        )
        with self.assertRaises(ValueError):
            self.registry.register(custom_b)

    def test_7_disabled_browser_resolution(self):
        b = self.registry.get("Chrome")
        self.assertIsNotNone(b)
        b.enabled = False
        resolved = self.registry.resolve("chrome")
        self.assertIsNone(resolved)
        self.assertFalse(self.registry.is_allowed("chrome"))

    def test_8_remove_browser(self):
        removed = self.registry.remove("Firefox")
        self.assertTrue(removed)
        self.assertIsNone(self.registry.resolve("firefox"))

    def test_9_invalid_register_type_raises(self):
        with self.assertRaises(ValueError):
            self.registry.register("invalid_string")


if __name__ == "__main__":
    unittest.main()
