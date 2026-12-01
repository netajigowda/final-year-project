"""
Unit tests for ApplicationDefinition model (Part 20).
"""

import unittest
from application.application_definition import ApplicationDefinition


class TestApplicationDefinition(unittest.TestCase):
    """
    Test suite for ApplicationDefinition creation, validation, alias normalization, and serialization.
    """

    def test_1_valid_application_definition_creation(self):
        app = ApplicationDefinition(
            name="Chrome",
            launch_identifier="chrome",
            close_identifier="chrome.exe",
            aliases=["chrome", "google chrome"],
            platform="windows",
            requires_confirmation=False,
            enabled=True,
        )
        self.assertEqual(app.name, "Chrome")
        self.assertEqual(app.launch_identifier, "chrome")
        self.assertEqual(app.close_identifier, "chrome.exe")
        self.assertEqual(app.platform, "windows")
        self.assertIn("chrome", app.aliases)
        self.assertIn("google chrome", app.aliases)

    def test_2_invalid_name_raises(self):
        with self.assertRaises(ValueError):
            ApplicationDefinition(
                name="",
                launch_identifier="chrome",
                close_identifier="chrome.exe",
            )

    def test_3_invalid_launch_identifier_raises(self):
        with self.assertRaises(ValueError):
            ApplicationDefinition(
                name="Chrome",
                launch_identifier="",
                close_identifier="chrome.exe",
            )

    def test_4_invalid_close_identifier_raises(self):
        with self.assertRaises(ValueError):
            ApplicationDefinition(
                name="Chrome",
                launch_identifier="chrome",
                close_identifier="  ",
            )

    def test_5_alias_normalization(self):
        app = ApplicationDefinition(
            name="VS Code",
            launch_identifier="code",
            close_identifier="Code.exe",
            aliases=["  VS Code  ", "VSCode", "code"],
        )
        self.assertIn("vs code", app.aliases)
        self.assertIn("vscode", app.aliases)
        self.assertIn("code", app.aliases)

    def test_6_matches_canonical_and_aliases(self):
        app = ApplicationDefinition(
            name="Calculator",
            launch_identifier="calc",
            close_identifier="calc.exe",
            aliases=["calc", "calculator"],
        )
        self.assertTrue(app.matches("Calculator"))
        self.assertTrue(app.matches("calculator"))
        self.assertTrue(app.matches("calc"))
        self.assertFalse(app.matches("notepad"))
        self.assertFalse(app.matches(""))

    def test_7_to_dict_serialization(self):
        app = ApplicationDefinition(
            name="Notepad",
            launch_identifier="notepad",
            close_identifier="notepad.exe",
            aliases=["notepad"],
        )
        d = app.to_dict()
        self.assertEqual(d["name"], "Notepad")
        self.assertEqual(d["launch_identifier"], "notepad")
        self.assertEqual(d["close_identifier"], "notepad.exe")
        self.assertTrue(d["enabled"])


if __name__ == "__main__":
    unittest.main()
