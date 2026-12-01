"""
Unit Tests for WorkflowDefinition in Part 27 — Intelligent Task Learning & Workflow Memory.
"""

import unittest
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_step import WorkflowStep


class TestWorkflowDefinition(unittest.TestCase):
    """
    Test suite for WorkflowDefinition data model creation, validation, and conversion.
    """

    def test_01_valid_creation(self):
        step = WorkflowStep(step_id="s1", order=1, intent="OPEN_APPLICATION")
        wf = WorkflowDefinition(
            workflow_id="wf_1",
            name="Test Workflow",
            description="Open app",
            normalized_trigger="open app",
            ordered_steps=[step],
            owner_user_id="user_owner",
        )
        self.assertEqual(wf.workflow_id, "wf_1")
        self.assertEqual(wf.name, "Test Workflow")
        self.assertEqual(wf.normalized_trigger, "open app")
        self.assertEqual(len(wf.ordered_steps), 1)
        self.assertEqual(wf.owner_user_id, "user_owner")
        self.assertTrue(wf.enabled)
        self.assertEqual(wf.last_execution_status, "NEVER_RUN")

    def test_02_invalid_creation_empty_fields(self):
        step = WorkflowStep(step_id="s1", order=1, intent="OPEN_APPLICATION")
        with self.assertRaises(ValueError):
            WorkflowDefinition(workflow_id="", name="Test", description="d", normalized_trigger="t", ordered_steps=[step], owner_user_id="u1")

        with self.assertRaises(ValueError):
            WorkflowDefinition(workflow_id="w1", name="", description="d", normalized_trigger="t", ordered_steps=[step], owner_user_id="u1")

        with self.assertRaises(ValueError):
            WorkflowDefinition(workflow_id="w1", name="n", description="d", normalized_trigger="", ordered_steps=[step], owner_user_id="u1")

        with self.assertRaises(ValueError):
            WorkflowDefinition(workflow_id="w1", name="n", description="d", normalized_trigger="t", ordered_steps=[step], owner_user_id="")

    def test_03_to_dict_and_from_dict(self):
        step = WorkflowStep(step_id="s1", order=1, intent="CREATE_FILE", sanitized_parameters={"filename": "notes.txt"})
        wf = WorkflowDefinition(
            workflow_id="wf_2",
            name="Create Note",
            description="Create notes.txt file",
            normalized_trigger="create note",
            ordered_steps=[step],
            owner_user_id="owner_100",
        )

        wf_dict = wf.to_dict()
        self.assertEqual(wf_dict["workflow_id"], "wf_2")
        self.assertEqual(wf_dict["ordered_steps"][0]["intent"], "CREATE_FILE")

        restored_wf = WorkflowDefinition.from_dict(wf_dict)
        self.assertEqual(restored_wf.workflow_id, wf.workflow_id)
        self.assertEqual(restored_wf.name, wf.name)
        self.assertEqual(restored_wf.owner_user_id, wf.owner_user_id)
        self.assertEqual(len(restored_wf.ordered_steps), 1)
        self.assertEqual(restored_wf.ordered_steps[0].intent, "CREATE_FILE")


if __name__ == "__main__":
    unittest.main()
