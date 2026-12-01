"""
Unit tests for ExecutionResult Model (Part 19).
"""

import unittest
from execution.execution_result import ExecutionResult
from execution.execution_state import ExecutionState
from execution.step_execution_result import StepExecutionResult


class TestExecutionResult(unittest.TestCase):
    """
    Test suite for ExecutionResult.
    """

    def test_default_initialization(self):
        res = ExecutionResult()
        self.assertFalse(res.success)
        self.assertEqual(res.state, "IDLE")
        self.assertEqual(res.completed_steps, 0)
        self.assertFalse(res.is_complete())

    def test_helper_methods(self):
        s1 = StepExecutionResult(step_id="s1", order=1, intent="SCROLL_DOWN", success=True)
        s2 = StepExecutionResult(step_id="s2", order=2, intent="SEARCH", success=False, error="Unsupported intent")

        res = ExecutionResult(
            success=False,
            state=ExecutionState.PARTIALLY_COMPLETED.value,
            plan_id="p1",
            total_steps=2,
            completed_steps=1,
            failed_step_id="s2",
            step_results=[s1, s2]
        )

        self.assertFalse(res.is_complete())
        self.assertTrue(res.has_failure())

        failed_step = res.get_failed_step()
        self.assertIsNotNone(failed_step)
        self.assertEqual(failed_step.step_id, "s2")

        completed = res.get_completed_steps()
        self.assertEqual(len(completed), 1)
        self.assertEqual(completed[0].step_id, "s1")

    def test_to_dict_conversion(self):
        res = ExecutionResult(
            success=True,
            state=ExecutionState.COMPLETED.value,
            plan_id="p100",
            total_steps=1,
            completed_steps=1
        )
        data = res.to_dict()
        self.assertTrue(data["success"])
        self.assertEqual(data["state"], "COMPLETED")
        self.assertEqual(data["plan_id"], "p100")


if __name__ == "__main__":
    unittest.main()
