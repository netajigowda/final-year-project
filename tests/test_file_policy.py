"""
Unit tests for FilePolicy path safety & filename validation (Part 22).
"""

import os
import unittest
from pathlib import Path
from file.file_policy import FilePolicy


class TestFilePolicy(unittest.TestCase):
    """
    Test suite for FilePolicy path traversal prevention, filename sanitization, and root confinement.
    """

    def setUp(self):
        self.base_dir = Path(os.getcwd()).resolve()
        self.policy = FilePolicy(base_dir=self.base_dir)

    def test_1_allowed_path_inside_workspace(self):
        valid_path = self.base_dir / "workspace" / "project.txt"
        is_allowed, resolved, err = self.policy.is_path_allowed(valid_path)
        self.assertTrue(is_allowed)
        self.assertIsNotNone(resolved)
        self.assertIsNone(err)

    def test_2_path_traversal_rejected(self):
        malicious_path = self.base_dir / "workspace" / ".." / ".." / "Windows" / "System32" / "cmd.exe"
        is_allowed, resolved, err = self.policy.is_path_allowed(malicious_path)
        self.assertFalse(is_allowed)
        self.assertIn("PATH_TRAVERSAL_REJECTED", err)

    def test_3_system_directory_rejected(self):
        is_allowed, resolved, err = self.policy.is_path_allowed("C:\\Windows\\System32")
        self.assertFalse(is_allowed)
        self.assertIn("FORBIDDEN_SYSTEM_PATH", err)

    def test_4_empty_path_rejected(self):
        is_allowed, resolved, err = self.policy.is_path_allowed("")
        self.assertFalse(is_allowed)
        self.assertIn("INVALID_PATH", err)

    def test_5_valid_filename(self):
        valid, err = self.policy.is_filename_valid("notes.txt")
        self.assertTrue(valid)
        self.assertIsNone(err)

    def test_6_illegal_characters_filename_rejected(self):
        for bad in ["file<1>.txt", "file>2.txt", "file:3.txt", 'file"4.txt', "file|5.txt", "file?6.txt", "file*7.txt"]:
            valid, err = self.policy.is_filename_valid(bad)
            self.assertFalse(valid, f"Filename '{bad}' should be rejected.")
            self.assertIn("INVALID_FILENAME", err)

    def test_7_reserved_windows_names_rejected(self):
        for reserved in ["CON.txt", "PRN", "AUX.log", "NUL", "COM1", "LPT1"]:
            valid, err = self.policy.is_filename_valid(reserved)
            self.assertFalse(valid, f"Reserved name '{reserved}' should be rejected.")
            self.assertIn("INVALID_FILENAME", err)

    def test_8_dangerous_extensions_flagged(self):
        for dangerous in ["app.exe", "script.bat", "run.cmd", "shell.ps1", "macro.vbs", "code.js"]:
            self.assertTrue(self.policy.is_extension_dangerous(dangerous), f"Extension for '{dangerous}' should be flagged dangerous.")

    def test_9_safe_extensions_not_flagged(self):
        for safe in ["document.pdf", "notes.txt", "image.png", "data.json", "code.py"]:
            self.assertFalse(self.policy.is_extension_dangerous(safe), f"Extension for '{safe}' should be safe.")


if __name__ == "__main__":
    unittest.main()
