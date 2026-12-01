"""
Unit tests for ExecutionState Enum (Part 19).
"""

import unittest
from execution.execution_state import ExecutionState


class TestExecutionState(unittest.TestCase):
    """
    Test suite for ExecutionState.
    """

    def test_execution_state_enum_values(self):
        self.assertEqual(ExecutionState.IDLE.value, "IDLE")
        self.assertEqual(ExecutionState.VALIDATING.value, "VALIDATING")
        self.assertEqual(ExecutionState.WAITING_CONFIRMATION.value, "WAITING_CONFIRMATION")
        self.assertEqual(ExecutionState.READY.value, "READY")
        self.assertEqual(ExecutionState.RUNNING.value, "RUNNING")
        self.assertEqual(ExecutionState.VERIFYING.value, "VERIFYING")
        self.assertEqual(ExecutionState.COMPLETED.value, "COMPLETED")
        self.assertEqual(ExecutionState.PARTIALLY_COMPLETED.value, "PARTIALLY_COMPLETED")
        self.assertEqual(ExecutionState.FAILED.value, "FAILED")
        self.assertEqual(ExecutionState.CANCELLED.value, "CANCELLED")
        self.assertEqual(ExecutionState.BLOCKED.value, "BLOCKED")
        self.assertEqual(ExecutionState.EMERGENCY_STOPPED.value, "EMERGENCY_STOPPED")

    def test_execution_state_str(self):
        self.assertEqual(str(ExecutionState.COMPLETED), "COMPLETED")
        self.assertEqual(str(ExecutionState.FAILED), "FAILED")


if __name__ == "__main__":
    unittest.main()
