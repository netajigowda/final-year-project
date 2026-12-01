"""
Unit tests for ApplicationRegistry (Part 20).
"""

import unittest
from application.application_definition import ApplicationDefinition
from application.application_registry import ApplicationRegistry


class TestApplicationRegistry(unittest.TestCase):
    """
    Test suite for ApplicationRegistry registration, alias resolution, defaults, and removal.
    """

    def setUp(self):
        self.registry = ApplicationRegistry(populate_defaults=True)

    def test_1_default_applications_populated(self):
        enabled_apps = self.registry.list_enabled()
        names = [app.name for app in enabled_apps]
        self.assertIn("Chrome", names)
        self.assertIn("Edge", names)
        self.assertIn("Firefox", names)
        self.assertIn("VS Code", names)
        self.assertIn("Notepad", names)
        self.assertIn("Calculator", names)

    def test_2_resolve_chrome(self):
        app1 = self.registry.resolve("chrome")
        app2 = self.registry.resolve("Google Chrome")
        app3 = self.registry.resolve("Chrome")
        self.assertIsNotNone(app1)
        self.assertEqual(app1.name, "Chrome")
        self.assertEqual(app1, app2)
        self.assertEqual(app1, app3)

    def test_3_resolve_vscode(self):
        app1 = self.registry.resolve("vscode")
        app2 = self.registry.resolve("VS Code")
        app3 = self.registry.resolve("visual studio code")
        self.assertIsNotNone(app1)
        self.assertEqual(app1.name, "VS Code")
        self.assertEqual(app1, app2)
        self.assertEqual(app1, app3)

    def test_4_resolve_calculator(self):
        app = self.registry.resolve("calc")
        self.assertIsNotNone(app)
        self.assertEqual(app.name, "Calculator")

    def test_5_resolve_unknown_application(self):
        app = self.registry.resolve("random-secret-program")
        self.assertIsNone(app)
        self.assertFalse(self.registry.is_allowed("random-secret-program"))

    def test_6_duplicate_alias_registration_raises(self):
        custom_app = ApplicationDefinition(
            name="CustomBrowser",
            launch_identifier="custom",
            close_identifier="custom.exe",
            aliases=["chrome"],  # Collides with Chrome
        )
        with self.assertRaises(ValueError):
            self.registry.register(custom_app)

    def test_7_disabled_application_resolution(self):
        app = self.registry.get("Chrome")
        self.assertIsNotNone(app)
        app.enabled = False
        resolved = self.registry.resolve("chrome")
        self.assertIsNone(resolved)
        self.assertFalse(self.registry.is_allowed("chrome"))

    def test_8_custom_application_registration(self):
        custom = ApplicationDefinition(
            name="Slack",
            launch_identifier="slack",
            close_identifier="slack.exe",
            aliases=["slack", "slack app"],
        )
        self.registry.register(custom)
        resolved = self.registry.resolve("slack app")
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.name, "Slack")

    def test_9_remove_application(self):
        removed = self.registry.remove("Notepad")
        self.assertTrue(removed)
        self.assertIsNone(self.registry.resolve("notepad"))

    def test_10_invalid_register_type_raises(self):
        with self.assertRaises(ValueError):
            self.registry.register("invalid_string_obj")


if __name__ == "__main__":
    unittest.main()
