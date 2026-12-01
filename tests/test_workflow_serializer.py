"""
Unit Tests for WorkflowSerializer in Part 27 — Intelligent Task Learning & Workflow Memory.
"""

import unittest
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_serializer import WorkflowSerializer
from workflow.workflow_step import WorkflowStep


class TestWorkflowSerializer(unittest.TestCase):
    """
    Test suite for WorkflowSerializer JSON serialization and deserialization safety.
    """

    def setUp(self):
        self.step = WorkflowStep(step_id="s1", order=1, intent="OPEN_URL", sanitized_parameters={"url": "https://python.org"})
        self.wf = WorkflowDefinition(
            workflow_id="wf_ser_1",
            name="Python Search",
            description="Open Python site",
            normalized_trigger="open python site",
            ordered_steps=[self.step],
            owner_user_id="user_owner",
        )

    def test_01_serialize_deserialize_valid(self):
        json_str = WorkflowSerializer.serialize(self.wf)
        self.assertIsInstance(json_str, str)
        self.assertIn("wf_ser_1", json_str)

        restored_wf, err = WorkflowSerializer.deserialize(json_str)
        self.assertIsNone(err)
        self.assertIsNotNone(restored_wf)
        self.assertEqual(restored_wf.workflow_id, "wf_ser_1")
        self.assertEqual(restored_wf.name, "Python Search")

    def test_02_malformed_json_rejection(self):
        # Syntax error
        wf, err = WorkflowSerializer.deserialize("{invalid_json: true,}")
        self.assertIsNone(wf)
        self.assertIn("MALFORMED_JSON_SYNTAX", err)

        # Missing required fields
        wf, err = WorkflowSerializer.deserialize('{"foo": "bar"}')
        self.assertIsNone(wf)
        self.assertIn("SCHEMA_VALIDATION_FAILED", err)

        # Empty string
        wf, err = WorkflowSerializer.deserialize("")
        self.assertIsNone(wf)
        self.assertIn("MALFORMED_JSON", err)

    def test_03_list_serialization(self):
        json_str = WorkflowSerializer.serialize_list([self.wf])
        self.assertIn("wf_ser_1", json_str)

        wfs, err = WorkflowSerializer.deserialize_list(json_str)
        self.assertIsNone(err)
        self.assertEqual(len(wfs), 1)
        self.assertEqual(wfs[0].workflow_id, "wf_ser_1")


if __name__ == "__main__":
    unittest.main()
