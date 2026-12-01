"""
Unit tests for StepExecutionResult Model (Part 19).
"""

import unittest
from execution.execution_state import ExecutionState
from execution.step_execution_result import StepExecutionResult


class TestStepExecutionResult(unittest.TestCase):
    """
    Test suite for StepExecutionResult.
    """

    def test_default_initialization(self):
        res = StepExecutionResult(step_id="s1", order=1, intent="SCROLL_DOWN")
        self.assertEqual(res.step_id, "s1")
        self.assertEqual(res.order, 1)
        self.assertEqual(res.intent, "SCROLL_DOWN")
        self.assertFalse(res.success)
        self.assertFalse(res.executed)
        self.assertFalse(res.verified)
        self.assertEqual(res.state, "IDLE")

    def test_to_dict_conversion(self):
        res = StepExecutionResult(
            step_id="s1",
            order=1,
            intent="SCROLL_DOWN",
            success=True,
            executed=True,
            verified=True,
            state=ExecutionState.COMPLETED.value,
            message="Scrolled down",
            action_result={"success": True, "action": "SCROLL_DOWN"}
        )
        data = res.to_dict()
        self.assertTrue(data["success"])
        self.assertTrue(data["executed"])
        self.assertTrue(data["verified"])
        self.assertEqual(data["state"], "COMPLETED")
        self.assertEqual(data["action_result"]["action"], "SCROLL_DOWN")


if __name__ == "__main__":
    unittest.main()
