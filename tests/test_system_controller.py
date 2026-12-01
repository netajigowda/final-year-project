"""
Comprehensive Unit Test Suite for SystemController, ActionExecutor, and Safety Gate Integration (Part 23).
Verifies read-only system queries, system state operations (Lock, Sleep, Restart, Shutdown), dry-run mode,
multi-user authentication & authorization boundaries, confirmation workflows, and AST static security rules.
"""

import ast
import inspect
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from assistant.assistant_intent import AssistantIntent, RiskLevel
from assistant.natural_language_parser import NaturalLanguageParser
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from confirmation.confirmation_state import ConfirmationState
from execution.task_executor import TaskExecutor
from file.file_policy import FilePolicy
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.validation_result import ValidationResult
from system.system_controller import SystemController
from system.system_definition import SystemDefinition, SystemOperation
from system.system_policy import SystemPolicy
from system.system_result import SystemResult
from system.system_verifier import SystemVerifier


class TestSystemControllerPart23(unittest.TestCase):
    """
    Exhaustive Test Suite for Part 23 — JARVIS System Control & Monitoring.
    """

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name).resolve()

        self.file_policy = FilePolicy(
            base_dir=self.base_path,
            config={"allowed_roots": [str(self.base_path)], "download_directory": str(self.base_path / "downloads")},
        )
        self.system_policy = SystemPolicy(file_policy=self.file_policy)
        self.controller = SystemController(
            policy=self.system_policy,
            file_policy=self.file_policy,
            config={"enabled": True, "real_actions_enabled": False},
        )
        self.action_executor = ActionExecutor(
            system_controller=self.controller,
            config={"enabled": True},
        )
        self.safety_gate = PlanSafetyGate()
        self.authz_mgr = AuthorizationManager()
        self.auth_mgr = AuthenticationManager()
        self.conf_mgr = ConfirmationManager(safety_gate=self.safety_gate)
        self.task_executor = TaskExecutor(
            action_executor=self.action_executor,
            plan_safety_gate=self.safety_gate,
            authorization_manager=self.authz_mgr,
            confirmation_manager=self.conf_mgr,
        )

        self.owner_user = User(user_id="owner_user", display_name="Primary Owner", role=UserRole.OWNER, is_active=True)
        self.guest_user = User(user_id="guest_user", display_name="Guest Visitor", role=UserRole.GUEST, is_active=True)
        self.unknown_user = User(user_id="usr_unk", display_name="unknown", role=UserRole.UNKNOWN, is_active=True)

    def tearDown(self):
        self.tmp_dir.cleanup()

    # 1. Battery Status
    def test_1_battery_status(self):
        res = self.controller.execute(SystemDefinition(operation=SystemOperation.BATTERY_STATUS))
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.BATTERY_STATUS.value)
        self.assertIn("has_battery", res.metadata)

    # 2. CPU Usage
    def test_2_cpu_usage(self):
        res = self.controller.execute(SystemDefinition(operation=SystemOperation.CPU_USAGE))
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.CPU_USAGE.value)
        self.assertEqual(res.unit, "%")
        self.assertGreaterEqual(res.value, 0.0)

    # 3. Memory Usage
    def test_3_memory_usage(self):
        res = self.controller.execute(SystemDefinition(operation=SystemOperation.MEMORY_USAGE))
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.MEMORY_USAGE.value)
        self.assertEqual(res.unit, "GB")
        self.assertGreater(res.value, 0.0)

    # 4. Disk Usage
    def test_4_disk_usage(self):
        res = self.controller.execute(SystemDefinition(operation=SystemOperation.DISK_USAGE, target=str(self.base_path)))
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.DISK_USAGE.value)
        self.assertEqual(res.unit, "GB")
        self.assertGreaterEqual(res.value, 0.0)

    # 5. System Information
    def test_5_system_information(self):
        res = self.controller.execute(SystemDefinition(operation=SystemOperation.SYSTEM_INFORMATION))
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.SYSTEM_INFORMATION.value)
        self.assertIn("system", res.metadata)

    # 6. Lock Dry-Run
    def test_6_lock_dry_run(self):
        res = self.controller.lock_system()
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.SYSTEM_LOCK.value)
        self.assertFalse(res.executed)
        self.assertIn("SIMULATION", res.message)

    # 7. Sleep Dry-Run
    def test_7_sleep_dry_run(self):
        res = self.controller.sleep_system()
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.SYSTEM_SLEEP.value)
        self.assertFalse(res.executed)
        self.assertIn("SIMULATION", res.message)

    # 8. Restart Dry-Run
    def test_8_restart_dry_run(self):
        res = self.controller.restart_system()
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.SYSTEM_RESTART.value)
        self.assertFalse(res.executed)
        self.assertIn("SIMULATION", res.message)

    # 9. Shutdown Dry-Run
    def test_9_shutdown_dry_run(self):
        res = self.controller.shutdown_system()
        self.assertTrue(res.success)
        self.assertEqual(res.operation, SystemOperation.SYSTEM_SHUTDOWN.value)
        self.assertFalse(res.executed)
        self.assertIn("SIMULATION", res.message)

    # 10. Unauthorized System Action (User is None)
    def test_10_unauthorized_system_action(self):
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK)
        plan = TaskPlan(plan_id="p1", original_request="Shutdown", steps=[step], overall_risk_level=RiskLevel.HIGH_RISK)
        is_authz, msg = self.authz_mgr.is_authorized(None, AssistantIntent.SYSTEM_SHUTDOWN, plan)
        self.assertFalse(is_authz)
        self.assertIn("unauthenticated", msg)

    # 11. Guest System Action
    def test_11_guest_system_action(self):
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK)
        plan = TaskPlan(plan_id="p1", original_request="Shutdown", steps=[step], overall_risk_level=RiskLevel.HIGH_RISK)
        is_authz, msg = self.authz_mgr.is_authorized(self.guest_user, AssistantIntent.SYSTEM_SHUTDOWN, plan)
        self.assertFalse(is_authz)
        self.assertIn("GUEST role is restricted", msg)

    # 12. Unknown User System Action
    def test_12_unknown_user_system_action(self):
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK)
        plan = TaskPlan(plan_id="p1", original_request="Shutdown", steps=[step], overall_risk_level=RiskLevel.HIGH_RISK)
        is_authz, msg = self.authz_mgr.is_authorized(self.unknown_user, AssistantIntent.SYSTEM_SHUTDOWN, plan)
        self.assertFalse(is_authz)
        self.assertIn("UNKNOWN role", msg)

    # 13. Missing Confirmation
    def test_13_missing_confirmation(self):
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
        plan = TaskPlan(plan_id="p1", original_request="Shutdown", steps=[step], overall_risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
        res = self.task_executor.execute_plan(plan, authenticated_user=self.owner_user)
        self.assertFalse(res.success)
        self.assertEqual(res.state, "WAITING_CONFIRMATION")

    # 14. Confirmation Rejection
    def test_14_confirmation_rejection(self):
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
        plan = TaskPlan(plan_id="p1", original_request="Shutdown", steps=[step], overall_risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
        req, _ = self.conf_mgr.request_confirmation(plan, authenticated_user=self.owner_user)
        rej_res = self.conf_mgr.process_user_response("no stop", self.owner_user.user_id, plan, req.confirmation_id)
        self.assertEqual(rej_res.state, ConfirmationState.REJECTED.value)

        exec_res = self.task_executor.execute_plan(plan, authenticated_user=self.owner_user, confirmation_id=req.confirmation_id)
        self.assertFalse(exec_res.success)
        self.assertEqual(exec_res.state, "WAITING_CONFIRMATION")

    # 15. Confirmation Approval
    def test_15_confirmation_approval(self):
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
        plan = TaskPlan(plan_id="p1", original_request="Shutdown", steps=[step], overall_risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
        req, _ = self.conf_mgr.request_confirmation(plan, authenticated_user=self.owner_user)
        app_res = self.conf_mgr.process_user_response("yes approve", self.owner_user.user_id, plan, req.confirmation_id)
        self.assertEqual(app_res.state, ConfirmationState.APPROVED.value)

        exec_res = self.task_executor.execute_plan(plan, authenticated_user=self.owner_user, confirmation_id=req.confirmation_id)
        self.assertTrue(exec_res.success)
        self.assertEqual(exec_res.state, "COMPLETED")

    # 16. PlanSafetyGate High Risk Classification
    def test_16_plan_safety_gate_high_risk_classification(self):
        high_risk_intents = [
            AssistantIntent.SYSTEM_SHUTDOWN,
            AssistantIntent.SYSTEM_RESTART,
            AssistantIntent.SYSTEM_SLEEP,
            AssistantIntent.SYSTEM_LOCK,
        ]
        for intent in high_risk_intents:
            step = TaskStep(step_id="s1", order=1, intent=intent, risk_level=RiskLevel.HIGH_RISK)
            plan = TaskPlan(plan_id=f"p_{intent.value}", original_request=intent.value, steps=[step])
            val_res = self.safety_gate.validate(plan)
            self.assertTrue(val_res.is_valid)
            self.assertTrue(val_res.is_safe)
            self.assertTrue(val_res.requires_confirmation)
            self.assertEqual(val_res.risk_level, "HIGH_RISK")

    # 17. ActionExecutor Dispatch
    def test_17_action_executor_dispatch(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="SYSTEM_LOCK")
        act_res = self.action_executor.execute(val_res)
        self.assertTrue(act_res.success)
        self.assertEqual(act_res.action, "SYSTEM_LOCK")
        self.assertFalse(act_res.executed)  # Dry-run executed=False

    # 18. TaskExecutor Integration
    def test_18_task_executor_integration(self):
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.GET_CPU_USAGE, risk_level=RiskLevel.SAFE)
        plan = TaskPlan(plan_id="p_cpu", original_request="Get CPU", steps=[step], overall_risk_level=RiskLevel.SAFE)
        exec_res = self.task_executor.execute_plan(plan, authenticated_user=self.owner_user)
        self.assertTrue(exec_res.success)
        self.assertEqual(exec_res.completed_steps, 1)

    # 19. Unsupported Operation
    def test_19_unsupported_operation(self):
        res = self.controller.execute({"operation": "NON_EXISTENT_OP"})
        self.assertFalse(res.success)
        self.assertIn("UNSUPPORTED_OPERATION", res.error)

    # 20. Dry-Run Mode Behavior
    def test_20_dry_run_mode(self):
        self.assertFalse(self.controller.real_actions_enabled)
        res_lock = self.controller.lock_system()
        res_sleep = self.controller.sleep_system()
        res_restart = self.controller.restart_system()
        res_shutdown = self.controller.shutdown_system()

        for res in [res_lock, res_sleep, res_restart, res_shutdown]:
            self.assertTrue(res.success)
            self.assertFalse(res.executed)
            self.assertTrue(res.metadata.get("dry_run"))

    # 21. Real-Action Flag Behavior
    def test_21_real_action_flag_behavior(self):
        ctrl = SystemController(config={"enabled": True, "real_actions_enabled": True})
        self.assertTrue(ctrl.real_actions_enabled)

    # 22. Forbidden Shell API Detection
    def test_22_forbidden_shell_api_detection(self):
        import system.system_controller
        source = inspect.getsource(system.system_controller)
        tree = ast.parse(source)

        for node in ast.walk(tree):
            # Check os.system calls
            if isinstance(node, ast.Attribute):
                if isinstance(node.value, ast.Name) and node.value.id == "os" and node.attr == "system":
                    self.fail("Forbidden call 'os.system' found in system_controller.py!")
            # Check eval/exec calls
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                    self.fail(f"Forbidden call '{node.func.id}' found in system_controller.py!")
            # Check subprocess shell=True
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Attribute) and getattr(node.func.value, "id", None) == "subprocess":
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            self.fail("Forbidden 'subprocess' with shell=True found in system_controller.py!")

    # 23. Boundary Test: No Direct OS calls outside SystemController / ActionExecutor
    def test_23_boundary_architecture_check(self):
        import assistant.assistant_core
        import planner.task_planner
        import safety.plan_safety_gate

        forbidden_modules = [assistant.assistant_core, planner.task_planner, safety.plan_safety_gate]
        for mod in forbidden_modules:
            source = inspect.getsource(mod)
            self.assertNotIn("pyautogui", source, f"Module {mod.__name__} contains forbidden 'pyautogui' OS import!")
            self.assertNotIn("os.system", source, f"Module {mod.__name__} contains forbidden 'os.system' call!")


if __name__ == "__main__":
    unittest.main()
