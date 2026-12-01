"""
Unit tests for BrowserDefinition model (Part 21).
"""

import unittest
from browser.browser_definition import BrowserDefinition


class TestBrowserDefinition(unittest.TestCase):
    """
    Test suite for BrowserDefinition creation, validation, alias normalization, and serialization.
    """

    def test_1_valid_browser_definition_creation(self):
        b_def = BrowserDefinition(
            name="Chrome",
            browser_type="chromium",
            aliases=["chrome", "google chrome"],
            platform="windows",
            requires_confirmation=False,
            supports_headless=True,
            enabled=True,
        )
        self.assertEqual(b_def.name, "Chrome")
        self.assertEqual(b_def.browser_type, "chromium")
        self.assertEqual(b_def.platform, "windows")
        self.assertIn("chrome", b_def.aliases)
        self.assertIn("google chrome", b_def.aliases)

    def test_2_invalid_name_raises(self):
        with self.assertRaises(ValueError):
            BrowserDefinition(
                name="",
                browser_type="chromium",
            )

    def test_3_invalid_browser_type_raises(self):
        with self.assertRaises(ValueError):
            BrowserDefinition(
                name="Chrome",
                browser_type=" ",
            )

    def test_4_alias_normalization(self):
        b_def = BrowserDefinition(
            name="Edge",
            browser_type="chromium",
            aliases=["  Microsoft Edge  ", "MS Edge", "edge"],
        )
        self.assertIn("edge", b_def.aliases)
        self.assertIn("microsoft edge", b_def.aliases)
        self.assertIn("ms edge", b_def.aliases)

    def test_5_matches_canonical_and_aliases(self):
        b_def = BrowserDefinition(
            name="Firefox",
            browser_type="firefox",
            aliases=["firefox", "mozilla firefox"],
        )
        self.assertTrue(b_def.matches("Firefox"))
        self.assertTrue(b_def.matches("firefox"))
        self.assertTrue(b_def.matches("mozilla firefox"))
        self.assertFalse(b_def.matches("chrome"))
        self.assertFalse(b_def.matches(""))

    def test_6_to_dict_serialization(self):
        b_def = BrowserDefinition(
            name="Chrome",
            browser_type="chromium",
            aliases=["chrome"],
        )
        d = b_def.to_dict()
        self.assertEqual(d["name"], "Chrome")
        self.assertEqual(d["browser_type"], "chromium")
        self.assertTrue(d["enabled"])
        self.assertTrue(d["supports_headless"])


if __name__ == "__main__":
    unittest.main()
