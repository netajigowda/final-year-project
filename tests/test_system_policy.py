"""
Unit tests for SystemPolicy read-only enforcement and prohibition checks (Part 23).
"""

import os
import unittest
from pathlib import Path
from file.file_policy import FilePolicy
from system.system_definition import SystemOperation
from system.system_policy import SystemPolicy


class TestSystemPolicy(unittest.TestCase):
    """
    Test suite for SystemPolicy read-only guidelines.
    """

    def setUp(self):
        self.base_dir = Path(os.getcwd()).resolve()
        self.file_policy = FilePolicy(base_dir=self.base_dir)
        self.policy = SystemPolicy(file_policy=self.file_policy)

    def test_1_read_only_operations_allowed(self):
        for op in SystemOperation:
            valid, err = self.policy.validate_operation(op)
            self.assertTrue(valid, f"Operation {op} should be allowed by SystemPolicy")
            self.assertIsNone(err)

    def test_2_modification_actions_prohibited(self):
        prohibited = [
            "shutdown_computer", "restart_system", "sleep_mode",
            "lock_screen", "kill_process", "terminate_app",
            "modify_registry", "change_firewall", "install_software", "exec_cmd"
        ]
        for act in prohibited:
            self.assertTrue(self.policy.is_modification_action(act), f"Action '{act}' should be flagged as modification")

    def test_3_safe_read_actions_not_flagged_as_modification(self):
        safe_actions = ["get_cpu_usage", "get_memory_usage", "get_battery_status", "get_os_information"]
        for act in safe_actions:
            self.assertFalse(self.policy.is_modification_action(act))

    def test_4_folder_contents_outside_policy_rejected(self):
        malicious_path = self.base_dir / ".." / ".." / "Windows" / "System32"
        valid, err = self.policy.validate_operation(SystemOperation.FOLDER_CONTENTS, target_path=str(malicious_path))
        self.assertFalse(valid)
        self.assertIn("POLICY_PATH_REJECTED", err)


if __name__ == "__main__":
    unittest.main()
