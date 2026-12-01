"""
Unit Tests for TaskStep in Part 15 — JARVIS Task Planner.
Tests TaskStep initialization, default factory parameters, dictionary serialization, and safety.
PURE TEST SUITE — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
from planner.task_step import TaskStep


class TestTaskStep(unittest.TestCase):
    """
    Test suite for TaskStep dataclass initialization and dictionary formatting.
    """

    def test_task_step_creation(self) -> None:
        """1. Verifies TaskStep creation with safe default parameters."""
        step = TaskStep(
            step_id="step_1",
            order=1,
            intent="OPEN_APPLICATION",
            target="Chrome",
            parameters={"application": "Chrome"},
            dependencies=[],
            risk_level="LOW_RISK",
            requires_confirmation=False,
            status="READY",
            explanation="Open Chrome application.",
        )
        self.assertEqual(step.step_id, "step_1")
        self.assertEqual(step.order, 1)
        self.assertEqual(step.intent, "OPEN_APPLICATION")
        self.assertEqual(step.target, "Chrome")
        self.assertEqual(step.parameters.get("application"), "Chrome")
        self.assertEqual(step.dependencies, [])
        self.assertEqual(step.risk_level, "LOW_RISK")
        self.assertFalse(step.requires_confirmation)
        self.assertEqual(step.status, "READY")

    def test_task_step_to_dict(self) -> None:
        """Verifies TaskStep to_dict dictionary serialization."""
        step = TaskStep(
            step_id="step_2",
            order=2,
            intent="SEARCH",
            target=None,
            parameters={"query": "Java"},
            dependencies=["step_1"],
            risk_level="SAFE",
            requires_confirmation=False,
            status="READY",
            explanation="Search query Java.",
        )
        d = step.to_dict()
        self.assertEqual(d["step_id"], "step_2")
        self.assertEqual(d["intent"], "SEARCH")
        self.assertEqual(d["dependencies"], ["step_1"])

    def test_safety_no_forbidden_imports(self) -> None:
        """Verifies source code of task_step contains no OS execution or pyautogui imports."""
        import planner.task_step as module
        src = inspect.getsource(module)
        forbidden = ["pyautogui", "subprocess", "os.system", "eval(", "exec("]
        for term in forbidden:
            self.assertNotIn(term, src, f"Forbidden term '{term}' found in task_step module!")


if __name__ == "__main__":
    unittest.main()
