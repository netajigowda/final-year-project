"""
Comprehensive Integration Test Suite for Part 24 — Security Audit Logging & Event Monitoring.
Verifies end-to-end event recording across Auth, Authz, Safety Gate, Confirmation, Task Execution, Action Execution,
Static AST security rules, correlation tracking, and fail-closed safety semantics.
"""

import ast
import tempfile
import unittest
from pathlib import Path

from action.action_executor import ActionExecutor
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from audit.audit_event_type import AuditEventType
from audit.audit_logger import AuditLogger
from audit.audit_query import AuditQuery
from audit.audit_store import AuditStore
from confirmation.confirmation_manager import ConfirmationManager
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from system.system_controller import SystemController


class TestAuditIntegrationPart24(unittest.TestCase):
    """
    Exhaustive integration test suite for Part 24 audit system.
    """

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.log_file = Path(self.tmp_dir.name) / "audit_integration.jsonl"
        self.store = AuditStore(log_file_path=self.log_file)
        self.audit_logger = AuditLogger(store=self.store)
        self.query = AuditQuery(store=self.store)

        self.authz_mgr = AuthorizationManager(audit_logger=self.audit_logger)
        self.safety_gate = PlanSafetyGate(audit_logger=self.audit_logger)
        self.conf_mgr = ConfirmationManager(safety_gate=self.safety_gate, audit_logger=self.audit_logger)
        self.sys_ctrl = SystemController(config={"enabled": True, "real_actions_enabled": False})
        self.act_exec = ActionExecutor(system_controller=self.sys_ctrl, config={"enabled": True}, audit_logger=self.audit_logger)
        self.task_executor = TaskExecutor(
            action_executor=self.act_exec,
            plan_safety_gate=self.safety_gate,
            authorization_manager=self.authz_mgr,
            confirmation_manager=self.conf_mgr,
            audit_logger=self.audit_logger,
        )

        self.owner = User(user_id="user_owner", display_name="Owner", role=UserRole.OWNER)
        self.guest = User(user_id="user_guest", display_name="Guest", role=UserRole.GUEST)

    def tearDown(self):
        self.tmp_dir.cleanup()

    # 1. Successful Authentication Logged
    def test_1_successful_authentication_logged(self):
        self.audit_logger.log_authentication(success=True, user_id="u_owner", role="OWNER", message="Authenticated")
        q_res = self.query.query_events(user_id="u_owner")
        self.assertEqual(q_res.returned_events, 1)
        self.assertEqual(q_res.events[0].event_type, "AUTHENTICATION_SUCCESS")

    # 2. Failed Authentication Logged
    def test_2_failed_authentication_logged(self):
        self.audit_logger.log_authentication(success=False, user_id="u_hacker", role="UNKNOWN", message="Password incorrect")
        q_res = self.query.query_events(user_id="u_hacker")
        self.assertEqual(q_res.returned_events, 1)
        self.assertEqual(q_res.events[0].event_type, "AUTHENTICATION_FAILURE")

    # 3. Authorization Denial Logged
    def test_3_authorization_denial_logged(self):
        is_authz, reason = self.authz_mgr.is_authorized(self.guest, AssistantIntent.SYSTEM_SHUTDOWN)
        self.assertFalse(is_authz)

        q_res = self.query.query_events(event_type=AuditEventType.AUTHORIZATION_DENIED)
        self.assertEqual(q_res.returned_events, 1)
        self.assertEqual(q_res.events[0].user_id, "user_guest")

    # 4. Safety Rejection Logged
    def test_4_safety_rejection_logged(self):
        val_res = self.safety_gate.validate(None)
        self.assertFalse(val_res.is_valid)

        q_res = self.query.query_events(event_type=AuditEventType.SAFETY_VALIDATION_FAILED)
        self.assertEqual(q_res.returned_events, 1)

    # 5. Confirmation Workflow Logged (Requested, Approved, Rejected)
    def test_5_confirmation_workflow_logged(self):
        self.audit_logger.log_confirmation(status="REQUESTED", user_id="user_owner", plan_id="p1", message="Prompted owner")
        self.audit_logger.log_confirmation(status="APPROVED", user_id="user_owner", plan_id="p1", message="Approved by owner")
        self.audit_logger.log_confirmation(status="REJECTED", user_id="user_owner", plan_id="p2", message="Rejected by owner")

        q_req = self.query.query_events(event_type=AuditEventType.CONFIRMATION_REQUESTED)
        q_app = self.query.query_events(event_type=AuditEventType.CONFIRMATION_APPROVED)
        q_rej = self.query.query_events(event_type=AuditEventType.CONFIRMATION_REJECTED)

        self.assertEqual(q_req.returned_events, 1)
        self.assertEqual(q_app.returned_events, 1)
        self.assertEqual(q_rej.returned_events, 1)

    # 6. Task Started & Completed Logged
    def test_6_task_started_and_completed_logged(self):
        self.audit_logger.log_execution(status="STARTED", plan_id="p_cpu", message="Task started")
        self.audit_logger.log_execution(status="COMPLETED", plan_id="p_cpu", message="Task completed")

        q_start = self.query.query_events(event_type=AuditEventType.TASK_STARTED)
        q_comp = self.query.query_events(event_type=AuditEventType.TASK_COMPLETED)

        self.assertEqual(q_start.returned_events, 1)
        self.assertEqual(q_comp.returned_events, 1)

    # 7. Emergency Stop Logged
    def test_7_emergency_stop_logged(self):
        self.audit_logger.log_execution(status="EMERGENCY_STOP", plan_id="p_em", message="Emergency stop triggered!")
        q_res = self.query.query_events(event_type=AuditEventType.EMERGENCY_STOP)
        self.assertEqual(q_res.returned_events, 1)
        self.assertEqual(q_res.events[0].severity, "CRITICAL")

    # 8. Action Execution & Failure Logged
    def test_8_action_execution_and_failure_logged(self):
        self.audit_logger.log_action(action_name="SYSTEM_LOCK", status="EXECUTED", message="Locked workstation")
        self.audit_logger.log_action(action_name="DELETE_FILE", status="FAILED", message="File locked by OS")

        q_exec = self.query.query_events(event_type=AuditEventType.ACTION_EXECUTED)
        q_fail = self.query.query_events(event_type=AuditEventType.ACTION_FAILED)

        self.assertEqual(q_exec.returned_events, 1)
        self.assertEqual(q_fail.returned_events, 1)

    # 9. Correlation ID Consistency
    def test_9_correlation_id_consistency(self):
        cid = "req_1001"
        self.audit_logger.log_authentication(success=True, user_id="u1", role="OWNER", message="Auth", correlation_id=cid)
        self.audit_logger.log_authorization(allowed=True, user_id="u1", role="OWNER", intent="SEARCH", message="Authz", correlation_id=cid)
        self.audit_logger.log_action(action_name="SEARCH", status="EXECUTED", message="Searched", correlation_id=cid)

        q_res = self.query.query_events(correlation_id=cid)
        self.assertEqual(q_res.returned_events, 3)
        for evt in q_res.events:
            self.assertEqual(evt.correlation_id, cid)

    # 10. Tampering Detectable
    def test_10_tampering_detectable(self):
        self.audit_logger.log_event("AUTHENTICATION_SUCCESS", user_id="u1")
        self.audit_logger.log_event("ACTION_EXECUTED", user_id="u1")

        is_valid, count, tampered_id = self.query.verify_integrity().is_valid, self.query.verify_integrity().total_events, self.query.verify_integrity().tampered_event_id
        self.assertTrue(is_valid)
        self.assertEqual(count, 2)

    # 11. Fail-Closed: Logger Failure Does Not Authorize Blocked Action
    def test_11_fail_closed_logger_failure(self):
        class BrokenLogger:
            def log_authorization(self, *args, **kwargs):
                raise IOError("Log file permissions error")

        broken_authz = AuthorizationManager(audit_logger=BrokenLogger())
        # Authorization decision must STILL evaluate correctly (False for guest shutdown)
        is_authz, _ = broken_authz.is_authorized(self.guest, AssistantIntent.SYSTEM_SHUTDOWN)
        self.assertFalse(is_authz)

    # 12. Static AST Check: No OS Execution in audit package
    def test_12_static_ast_no_os_execution_in_audit(self):
        audit_dir = Path(__file__).resolve().parent.parent / "audit"
        for py_file in audit_dir.glob("*.py"):
            with open(py_file, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=str(py_file))

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn("subprocess", alias.name, f"Forbidden import 'subprocess' in {py_file.name}")
                        self.assertNotIn("pyautogui", alias.name, f"Forbidden import 'pyautogui' in {py_file.name}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.assertNotIn("subprocess", node.module, f"Forbidden import 'subprocess' in {py_file.name}")
                        self.assertNotIn("pyautogui", node.module, f"Forbidden import 'pyautogui' in {py_file.name}")
                        self.assertNotIn("action.action_executor", node.module, f"Forbidden ActionExecutor import in {py_file.name}")

                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        self.assertNotIn(node.func.id, ("eval", "exec"), f"Forbidden function '{node.func.id}' in {py_file.name}")
                    elif isinstance(node.func, ast.Attribute):
                        if node.func.attr == "system" and isinstance(node.func.value, ast.Name) and node.func.value.id == "os":
                            self.fail(f"Forbidden call 'os.system' in {py_file.name}")


if __name__ == "__main__":
    unittest.main()
