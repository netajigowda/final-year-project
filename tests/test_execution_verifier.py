"""
Unit tests for ExecutionVerifier (Part 19).
"""

import unittest
from action.action_result import ActionResult
from execution.execution_verifier import ExecutionVerifier
from planner.task_step import TaskStep


class TestExecutionVerifier(unittest.TestCase):
    """
    Test suite for ExecutionVerifier.
    """

    def setUp(self):
        self.verifier = ExecutionVerifier()
        self.step = TaskStep(step_id="s1", order=1, intent="SCROLL_DOWN")

    def test_verify_successful_action(self):
        act_res = ActionResult(success=True, action="SCROLL_DOWN", executed=True, message="Scrolled down")
        res = self.verifier.verify(self.step, act_res)
        self.assertTrue(res.verified)
        self.assertEqual(res.status, "EXECUTION_CONFIRMED")
        self.assertIn("execution reported success", res.message.lower())

    def test_verify_failed_action(self):
        act_res = ActionResult(success=False, action="SCROLL_DOWN", executed=False, message="Action disabled")
        res = self.verifier.verify(self.step, act_res)
        self.assertFalse(res.verified)
        self.assertEqual(res.status, "FAILED")

    def test_verify_none_action_result(self):
        res = self.verifier.verify(self.step, None)
        self.assertFalse(res.verified)
        self.assertEqual(res.status, "FAILED")


if __name__ == "__main__":
    unittest.main()
