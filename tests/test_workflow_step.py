"""
Unit Tests for WorkflowStep in Part 27 — Intelligent Task Learning & Workflow Memory.
"""

import unittest
from workflow.workflow_step import WorkflowStep


class TestWorkflowStep(unittest.TestCase):
    """
    Test suite for WorkflowStep model.
    """

    def test_01_valid_creation(self):
        step = WorkflowStep(
            step_id="step_1",
            order=1,
            intent="OPEN_URL",
            sanitized_parameters={"url": "https://example.com"},
            dependency_information=[],
            expected_action_type="BROWSER",
        )
        self.assertEqual(step.step_id, "step_1")
        self.assertEqual(step.order, 1)
        self.assertEqual(step.intent, "OPEN_URL")
        self.assertEqual(step.sanitized_parameters["url"], "https://example.com")

    def test_02_invalid_parameters(self):
        with self.assertRaises(ValueError):
            WorkflowStep(step_id="", order=1, intent="OPEN_URL")

        with self.assertRaises(ValueError):
            WorkflowStep(step_id="s1", order=0, intent="OPEN_URL")

        with self.assertRaises(ValueError):
            WorkflowStep(step_id="s1", order=1, intent="")

    def test_03_serialization_cycle(self):
        step = WorkflowStep(
            step_id="step_99",
            order=2,
            intent="CREATE_FOLDER",
            sanitized_parameters={"folder_name": "Project"},
        )
        d = step.to_dict()
        restored = WorkflowStep.from_dict(d)
        self.assertEqual(restored.step_id, "step_99")
        self.assertEqual(restored.order, 2)
        self.assertEqual(restored.intent, "CREATE_FOLDER")
        self.assertEqual(restored.sanitized_parameters["folder_name"], "Project")


if __name__ == "__main__":
    unittest.main()
