"""
Unit tests for SystemDefinition and SystemOperation enum (Part 23).
"""

import unittest
from system.system_definition import SystemDefinition, SystemOperation


class TestSystemDefinition(unittest.TestCase):
    """
    Test suite for SystemDefinition data structures and operation enums.
    """

    def test_1_all_17_operations_defined(self):
        expected_ops = {
            "CPU_USAGE", "MEMORY_USAGE", "MEMORY_TOTAL", "MEMORY_AVAILABLE",
            "BATTERY_STATUS", "DISK_USAGE", "OS_INFORMATION", "HOSTNAME",
            "CPU_CORE_COUNT", "ACTIVE_APPLICATION", "NETWORK_STATUS", "FOLDER_CONTENTS",
            "SYSTEM_INFORMATION", "SYSTEM_LOCK", "SYSTEM_SLEEP", "SYSTEM_RESTART", "SYSTEM_SHUTDOWN"
        }
        actual_ops = {op.value for op in SystemOperation}
        self.assertEqual(expected_ops, actual_ops)

    def test_2_system_definition_instantiation(self):
        req = SystemDefinition(
            operation=SystemOperation.CPU_USAGE,
            target=None,
            parameters={"interval": 0.1},
        )
        self.assertEqual(req.operation, SystemOperation.CPU_USAGE)
        self.assertIsNone(req.target)
        self.assertEqual(req.parameters.get("interval"), 0.1)

    def test_3_system_definition_string_enum_coercion(self):
        req = SystemDefinition(operation="BATTERY_STATUS")
        self.assertEqual(req.operation, SystemOperation.BATTERY_STATUS)


if __name__ == "__main__":
    unittest.main()
