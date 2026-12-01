"""
Unit tests for ActionResult model in Part 8 — Safe Computer Action Execution.
"""

import unittest
from action.action_result import ActionResult


class TestActionResult(unittest.TestCase):
    """
    Test suite for ActionResult dataclass creation and dictionary conversion.
    """

    def test_action_result_fields_and_dict(self) -> None:
        """Test ActionResult attributes and to_dict serialization."""
        res = ActionResult(
            success=True,
            action="LEFT_CLICK",
            message="Left click executed",
            executed=True,
        )

        self.assertTrue(res.success)
        self.assertTrue(res.executed)
        self.assertEqual(res.action, "LEFT_CLICK")
        self.assertEqual(res.message, "Left click executed")

        d = res.to_dict()
        self.assertEqual(d["action"], "LEFT_CLICK")
        self.assertTrue(d["success"])
        self.assertTrue(d["executed"])
        self.assertIn("timestamp", d)


if __name__ == "__main__":
    unittest.main()
