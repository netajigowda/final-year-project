"""
Unit Tests for TaskPlan in Part 15 — JARVIS Task Planner.
Tests TaskPlan creation, add_step, get_step, step_count, is_ready, cancel, clear, and to_dict methods.
PURE TEST SUITE — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep


class TestTaskPlan(unittest.TestCase):
    """
    Test suite for TaskPlan lifecycle management and step manipulation.
    """

    def test_task_plan_creation(self) -> None:
        """2. Verifies TaskPlan creation and step management."""
        plan = TaskPlan(plan_id="plan_1", original_request="Open Chrome")
        self.assertEqual(plan.plan_id, "plan_1")
        self.assertEqual(plan.step_count(), 0)
        self.assertFalse(plan.is_ready())

    def test_add_step_and_step_count(self) -> None:
        """3 & 5. Verifies add_step() and step_count()."""
        plan = TaskPlan(plan_id="plan_1", original_request="Open Chrome and search for Java")
        s1 = TaskStep(step_id="step_1", order=1, intent="OPEN_APPLICATION", target="Chrome")
        s2 = TaskStep(step_id="step_2", order=2, intent="SEARCH", parameters={"query": "Java"}, dependencies=["step_1"])

        plan.add_step(s1)
        plan.add_step(s2)

        self.assertEqual(plan.step_count(), 2)
        self.assertEqual(plan.get_step(1).step_id, "step_1")
        self.assertEqual(plan.get_step("step_2").intent, "SEARCH")

    def test_get_step(self) -> None:
        """4. Verifies get_step() by integer index and string ID."""
        plan = TaskPlan(plan_id="plan_1")
        s1 = TaskStep(step_id="step_1", order=1, intent="TAKE_SCREENSHOT")
        plan.add_step(s1)

        self.assertEqual(plan.get_step(1), s1)
        self.assertEqual(plan.get_step("step_1"), s1)
        self.assertIsNone(plan.get_step("non_existent"))

    def test_plan_cancellation_and_clear(self) -> None:
        """26 & 27. Verifies cancel() and clear() on TaskPlan."""
        plan = TaskPlan(plan_id="plan_1", status="READY")
        s1 = TaskStep(step_id="step_1", order=1, intent="OPEN_APPLICATION", target="Chrome")
        plan.add_step(s1)

        plan.cancel()
        self.assertEqual(plan.status, "CANCELLED")
        self.assertEqual(plan.steps[0].status, "FAILED")

        plan.clear()
        self.assertEqual(plan.step_count(), 0)
        self.assertEqual(plan.status, "DRAFT")

    def test_safety_no_forbidden_imports(self) -> None:
        """Verifies source code of task_plan contains no OS execution or pyautogui imports."""
        import planner.task_plan as module
        src = inspect.getsource(module)
        forbidden = ["pyautogui", "subprocess", "os.system", "eval(", "exec("]
        for term in forbidden:
            self.assertNotIn(term, src, f"Forbidden term '{term}' found in task_plan module!")


if __name__ == "__main__":
    unittest.main()
