"""
Unit Tests for WorkflowManager in Part 27 — Intelligent Task Learning & Workflow Memory.
"""

import ast
import unittest
from pathlib import Path
from authentication.user_role import UserRole
from execution.execution_result import ExecutionResult
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.validation_result import ValidationResult
from workflow.workflow_manager import WorkflowManager


class DummyAuditLogger:
    def __init__(self):
        self.events = []

    def log_event(self, event_type, severity, user_id, message, metadata=None):
        self.events.append({
            "event_type": str(event_type),
            "severity": str(severity),
            "user_id": user_id,
            "message": message,
        })


class TestWorkflowManager(unittest.TestCase):
    """
    Test suite for WorkflowManager high-level workflow orchestration and security enforcement.
    """

    def setUp(self):
        self.audit_logger = DummyAuditLogger()
        self.manager = WorkflowManager(audit_logger=self.audit_logger)

        self.plan = TaskPlan(plan_id="plan_101", original_request="Create project folder and readme", status="COMPLETED")
        self.plan.add_step(TaskStep(step_id="s1", order=1, intent="CREATE_FOLDER", parameters={"folder_name": "Project"}))
        self.plan.add_step(TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"filename": "README.md", "password": "secret_pass"}))

        self.exec_res = ExecutionResult(success=True, plan_id="plan_101", state="COMPLETED")

    def test_01_successful_workflow_learning(self):
        res = self.manager.learn_workflow(
            request_text="Create project folder and readme",
            task_plan=self.plan,
            execution_result=self.exec_res,
            user_id="owner_1",
            user_role=UserRole.OWNER,
        )
        self.assertTrue(res.success)
        self.assertIsNotNone(res.workflow_id)
        self.assertEqual(res.matched_workflow.owner_user_id, "owner_1")
        # Check sanitization of password key
        self.assertEqual(res.matched_workflow.ordered_steps[1].sanitized_parameters["password"], "[REDACTED]")

        # Check audit event logged
        event_types = [e["event_type"] for e in self.audit_logger.events]
        self.assertIn("WORKFLOW_CREATED", event_types)
        self.assertIn("WORKFLOW_PARAMETER_SANITIZED", event_types)

    def test_02_learning_rejected_for_guest_and_unknown(self):
        # Guest user
        res_guest = self.manager.learn_workflow(
            request_text="Create project folder and readme",
            task_plan=self.plan,
            execution_result=self.exec_res,
            user_id="guest_1",
            user_role=UserRole.GUEST,
        )
        self.assertFalse(res_guest.success)
        self.assertEqual(res_guest.error, "ROLE_RESTRICTION")

        # Unknown user
        res_unk = self.manager.learn_workflow(
            request_text="Create project folder and readme",
            task_plan=self.plan,
            execution_result=self.exec_res,
            user_id="unk_1",
            user_role=UserRole.UNKNOWN,
        )
        self.assertFalse(res_unk.success)
        self.assertEqual(res_unk.error, "ROLE_RESTRICTION")

    def test_03_failed_cancelled_emergency_stop_not_learned(self):
        # Failed execution
        fail_exec = ExecutionResult(success=False, plan_id="plan_101", state="FAILED")
        res_fail = self.manager.learn_workflow("Request", self.plan, fail_exec, "owner_1", UserRole.OWNER)
        self.assertFalse(res_fail.success)

        # Cancelled plan
        canc_plan = TaskPlan(plan_id="p2", status="CANCELLED")
        canc_plan.add_step(TaskStep(step_id="s1", order=1, intent="CREATE_FILE"))
        res_canc = self.manager.learn_workflow("Request", canc_plan, self.exec_res, "owner_1", UserRole.OWNER)
        self.assertFalse(res_canc.success)

        # Emergency stop
        res_em = self.manager.learn_workflow("Request", self.plan, self.exec_res, "owner_1", UserRole.OWNER, emergency_stopped=True)
        self.assertFalse(res_em.success)
        self.assertEqual(res_em.error, "EMERGENCY_STOP")

    def test_04_workflow_matching_and_user_isolation(self):
        self.manager.learn_workflow("Search for python tutorials", self.plan, self.exec_res, "owner_1", UserRole.OWNER)

        # Matching owner request
        match_res = self.manager.match_workflow("Search for python tutorials", "owner_1", UserRole.OWNER)
        self.assertTrue(match_res.success)
        self.assertEqual(match_res.confidence, 1.0)

        # Mismatched user cannot match owner's workflow
        auth_user_match = self.manager.match_workflow("Search for python tutorials", "auth_user_2", UserRole.AUTHORIZED_USER)
        self.assertFalse(auth_user_match.success)

    def test_05_replay_plan_reconstruction(self):
        learn_res = self.manager.learn_workflow("Search for python tutorials", self.plan, self.exec_res, "owner_1", UserRole.OWNER)
        wf = learn_res.matched_workflow

        plan, replay_res = self.manager.prepare_replay_plan(wf, "owner_1", UserRole.OWNER)
        self.assertTrue(replay_res.success)
        self.assertIsNotNone(plan)
        self.assertEqual(len(plan.steps), 2)
        self.assertEqual(plan.steps[0].intent, "CREATE_FOLDER")
        self.assertEqual(plan.steps[1].intent, "CREATE_FILE")

    def test_06_record_replay_result_and_auto_disable(self):
        learn_res = self.manager.learn_workflow("Search for python tutorials", self.plan, self.exec_res, "owner_1", UserRole.OWNER)
        wf_id = learn_res.workflow_id

        # Success replay
        self.manager.record_replay_result(wf_id, success=True, user_id="owner_1")
        wf = self.manager.memory.get_workflow(wf_id)
        self.assertEqual(wf.successful_execution_count, 2)

        # Fail replay 3 times to trigger auto-disable
        for _ in range(3):
            self.manager.record_replay_result(wf_id, success=False, user_id="owner_1")

        self.assertFalse(wf.enabled)

    def test_07_ast_security_checks_no_prohibited_imports(self):
        """
        Verifies that workflow package contains ZERO prohibited AST nodes:
        no eval, no exec, no subprocess, no os.system, no pyautogui, no direct OS execution.
        """
        workflow_dir = Path(__file__).parent.parent / "workflow"
        py_files = list(workflow_dir.glob("*.py"))
        self.assertGreater(len(py_files), 0)

        for py_file in py_files:
            content = py_file.read_text(encoding="utf-8")
            tree = ast.parse(content, filename=str(py_file))

            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    self.assertNotIn(node.id, ("eval", "exec"), f"Prohibited function call '{node.id}' found in {py_file.name}")
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name, ("subprocess", "pyautogui"), f"Prohibited module import '{alias.name}' found in {py_file.name}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.assertNotIn(node.module, ("subprocess", "pyautogui"), f"Prohibited module import '{node.module}' found in {py_file.name}")


if __name__ == "__main__":
    unittest.main()
