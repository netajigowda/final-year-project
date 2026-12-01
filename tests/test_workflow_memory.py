"""
Unit Tests for WorkflowMemory in Part 27 — Intelligent Task Learning & Workflow Memory.
"""

import unittest
import tempfile
from pathlib import Path
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_memory import WorkflowMemory
from workflow.workflow_step import WorkflowStep


class TestWorkflowMemory(unittest.TestCase):
    """
    Test suite for WorkflowMemory repository and user isolation.
    """

    def setUp(self):
        self.memory = WorkflowMemory()
        self.step = WorkflowStep(step_id="s1", order=1, intent="OPEN_APPLICATION")
        self.wf1 = WorkflowDefinition(
            workflow_id="wf_owner_1",
            name="Owner Workflow",
            description="Owner task",
            normalized_trigger="owner task",
            ordered_steps=[self.step],
            owner_user_id="user_owner",
        )
        self.wf2 = WorkflowDefinition(
            workflow_id="wf_auth_1",
            name="Auth Workflow",
            description="Auth user task",
            normalized_trigger="auth task",
            ordered_steps=[self.step],
            owner_user_id="user_auth",
        )

    def test_01_save_and_retrieve(self):
        ok, msg = self.memory.save_workflow(self.wf1)
        self.assertTrue(ok)
        retrieved = self.memory.get_workflow("wf_owner_1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Owner Workflow")

    def test_02_user_isolation(self):
        self.memory.save_workflow(self.wf1)
        self.memory.save_workflow(self.wf2)

        # Access with matching user_id
        wf_owner = self.memory.get_workflow("wf_owner_1", user_id="user_owner")
        self.assertIsNotNone(wf_owner)

        # Access with mismatched user_id should be blocked (return None)
        wf_blocked = self.memory.get_workflow("wf_owner_1", user_id="user_auth")
        self.assertIsNone(wf_blocked)

        # List workflows per user
        owner_wfs = self.memory.list_workflows_for_user("user_owner")
        self.assertEqual(len(owner_wfs), 1)
        self.assertEqual(owner_wfs[0].workflow_id, "wf_owner_1")

        auth_wfs = self.memory.list_workflows_for_user("user_auth")
        self.assertEqual(len(auth_wfs), 1)
        self.assertEqual(auth_wfs[0].workflow_id, "wf_auth_1")

    def test_03_disable_and_delete(self):
        self.memory.save_workflow(self.wf1)
        dis_ok, _ = self.memory.disable_workflow("wf_owner_1", user_id="user_owner")
        self.assertTrue(dis_ok)
        self.assertFalse(self.wf1.enabled)

        del_ok, _ = self.memory.delete_workflow("wf_owner_1", user_id="user_owner")
        self.assertTrue(del_ok)
        self.assertIsNone(self.memory.get_workflow("wf_owner_1"))

    def test_04_file_persistence(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = Path(tmp_dir) / "workflows.json"
            mem_file = WorkflowMemory(storage_path=file_path)
            mem_file.save_workflow(self.wf1)

            # Reload from disk
            mem_reload = WorkflowMemory(storage_path=file_path)
            loaded_wf = mem_reload.get_workflow("wf_owner_1")
            self.assertIsNotNone(loaded_wf)
            self.assertEqual(loaded_wf.name, "Owner Workflow")


if __name__ == "__main__":
    unittest.main()
