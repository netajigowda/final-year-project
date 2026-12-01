"""
End-to-End Integration Tests for Part 28 — Proactive Task Scheduling & Background Automation Engine.
"""

import os
import tempfile
import unittest

from pathlib import Path
from audit.audit_logger import AuditLogger
from audit.audit_query import AuditQuery
from audit.audit_store import AuditStore
from authentication.user_role import UserRole
from automation.schedule_store import ScheduleStore
from automation.task_scheduler import TaskScheduler
from confirmation.confirmation_manager import ConfirmationManager
from execution.task_executor import TaskExecutor
from identity.identity_manager import IdentityManager
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from workflow.workflow_manager import WorkflowManager
from workflow.workflow_memory import WorkflowMemory


class DummyIdentityManager:
    def __init__(self, active: bool = True):
        self.active = active

    def is_session_active(self, user_id: str) -> bool:
        return self.active


class TestScheduleIntegration(unittest.TestCase):
    """
    Integration tests covering Part 28 scheduling with audit logging, Part 27 workflow replay,
    identity gating, safety gate validation, and confirmation handling.
    """

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.audit_file = os.path.join(self.temp_dir, "test_audit.jsonl")
        self.sched_file = os.path.join(self.temp_dir, "test_sched.json")
        self.wf_file = os.path.join(self.temp_dir, "test_wf.json")

        self.audit_store = AuditStore(log_file_path=self.audit_file)
        self.audit_logger = AuditLogger(store=self.audit_store)
        self.audit_query = AuditQuery(store=self.audit_store)
        self.sched_store = ScheduleStore(storage_file=self.sched_file)
        self.wf_memory = WorkflowMemory(storage_path=Path(self.wf_file))
        self.wf_manager = WorkflowManager(memory=self.wf_memory, audit_logger=self.audit_logger)

        self.safety_gate = PlanSafetyGate()
        self.confirmation_manager = ConfirmationManager(audit_logger=self.audit_logger)
        self.identity_mgr = DummyIdentityManager(active=True)

        self.scheduler = TaskScheduler(
            store=self.sched_store,
            workflow_manager=self.wf_manager,
            safety_gate=self.safety_gate,
            confirmation_manager=self.confirmation_manager,
            identity_manager=self.identity_mgr,
            audit_logger=self.audit_logger,
        )

    def tearDown(self):
        if os.path.exists(self.temp_dir):
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_01_scheduled_task_audit_logging(self):
        res = self.scheduler.schedule_task(
            target_request="Open google website",
            owner_user_id="owner_1",
            user_role=UserRole.OWNER,
            name="Audit Test Task",
            delay_seconds=15.0,
        )
        self.assertTrue(res.success)

        # Verify audit event logged
        query_res = self.audit_query.query_events(event_type="SCHEDULED_TASK_CREATED")
        self.assertEqual(len(query_res.events), 1)
        self.assertIn("Audit Test Task", query_res.events[0].message)

    def test_02_unattended_identity_session_blocking(self):
        # Disable identity session
        self.identity_mgr.active = False

        res = self.scheduler.schedule_task(
            target_request="Open google website",
            owner_user_id="owner_1",
            user_role=UserRole.OWNER,
            requires_attended_identity=True,
            delay_seconds=10.0,
        )
        task = self.sched_store.get_task(res.task_id)
        task.next_run_at = 100.0
        self.sched_store.save_task(task)

        trig_res = self.scheduler.evaluate_and_trigger_due_tasks(current_time=105.0)
        self.assertEqual(len(trig_res), 1)
        self.assertFalse(trig_res[0].success)
        self.assertEqual(trig_res[0].error, "UNATTENDED_EXECUTION_BLOCKED")

        # Verify blocked audit event
        query_res = self.audit_query.query_events(event_type="UNATTENDED_EXECUTION_BLOCKED")
        self.assertEqual(len(query_res.events), 1)

    def test_03_scheduled_part27_workflow_replay(self):
        # Learn a workflow in Part 27
        plan = TaskPlan(plan_id="p1", original_request="Search for Java tutorials", status="COMPLETED")
        plan.add_step(TaskStep(step_id="s1", order=1, intent="SEARCH", parameters={"query": "Java tutorials"}))
        exec_res = type("ExecutionResult", (), {"success": True})()

        learn_res = self.wf_manager.learn_workflow(
            "Search for Java tutorials",
            plan,
            exec_res,
            user_id="owner_1",
            user_role=UserRole.OWNER,
            name="Java Search Macro",
        )
        self.assertTrue(learn_res.success)
        wf_id = learn_res.workflow_id

        # Schedule the learned workflow
        sched_res = self.scheduler.schedule_task(
            target_request="Search for Java tutorials",
            owner_user_id="owner_1",
            user_role=UserRole.OWNER,
            workflow_id=wf_id,
            delay_seconds=10.0,
        )
        self.assertTrue(sched_res.success)

        task = self.sched_store.get_task(sched_res.task_id)
        task.next_run_at = 200.0
        self.sched_store.save_task(task)

        # Trigger scheduled task -> replays workflow
        trig_res = self.scheduler.evaluate_and_trigger_due_tasks(current_time=205.0)
        self.assertEqual(len(trig_res), 1)
        self.assertTrue(trig_res[0].success)

    def test_04_no_direct_os_execution_code_in_automation(self):
        """AST check verifying automation package performs zero direct OS calls."""
        import ast

        automation_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "automation"))
        forbidden_calls = {"eval", "exec"}
        forbidden_modules = {"pyautogui", "subprocess", "os.system"}

        for root, _, files in os.walk(automation_dir):
            for file in files:
                if file.endswith(".py"):
                    filepath = os.path.join(root, file)
                    with open(filepath, "r", encoding="utf-8") as f:
                        tree = ast.parse(f.read(), filename=filepath)

                    for node in ast.walk(tree):
                        if isinstance(node, ast.Import):
                            for alias in node.names:
                                self.assertNotIn(
                                    alias.name,
                                    forbidden_modules,
                                    f"Direct OS module import '{alias.name}' forbidden in automation package: {filepath}",
                                )
                        elif isinstance(node, ast.ImportFrom):
                            self.assertNotIn(
                                node.module,
                                forbidden_modules,
                                f"Direct OS module import from '{node.module}' forbidden in automation package: {filepath}",
                            )
                        elif isinstance(node, ast.Call):
                            if isinstance(node.func, ast.Name):
                                self.assertNotIn(
                                    node.func.id,
                                    forbidden_calls,
                                    f"Forbidden call '{node.func.id}' in automation package: {filepath}",
                                )


if __name__ == "__main__":
    unittest.main()
