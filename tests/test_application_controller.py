"""
Comprehensive unit test suite for ApplicationController and ActionExecutor integration (Part 20).
Verifies application resolution, availability handling, platform check, confirmation gating,
authorization checks, ActionExecutor gateway compliance, and static safety AST rules.
"""

import ast
import inspect
import sys
import unittest
from unittest.mock import MagicMock
from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from application.application_controller import ApplicationController
from application.application_definition import ApplicationDefinition
from application.application_registry import ApplicationRegistry
from application.application_result import ApplicationResult
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from execution.execution_state import ExecutionState
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.validation_result import ValidationResult


class TestApplicationController(unittest.TestCase):
    """
    Test suite for ApplicationController and ActionExecutor integration.
    """

    def setUp(self):
        self.registry = ApplicationRegistry(populate_defaults=True)
        # Default mock availability: All registered apps available
        self.controller = ApplicationController(
            registry=self.registry,
            config={"enabled": True, "real_actions_enabled": False},
            availability_checker=lambda app: True,
        )
        self.action_executor = ActionExecutor(
            config={"enabled": True},
            application_controller=self.controller,
        )

        self.safety_gate = PlanSafetyGate()
        self.authz_mgr = AuthorizationManager()

        self.auth_mgr = AuthenticationManager(min_confidence=0.70)
        self.auth_mgr.register_owner("owner_user", "Owner", {"token": "secret"})
        self.auth_mgr.authenticate({"user_id": "owner_user", "token": "secret", "simulated_confidence": 0.95})
        self.owner = self.auth_mgr.get_current_user()

        self.conf_mgr = ConfirmationManager(timeout_seconds=30.0)

        self.task_executor = TaskExecutor(
            action_executor=self.action_executor,
            plan_safety_gate=self.safety_gate,
            authorization_manager=self.authz_mgr,
            confirmation_manager=self.conf_mgr,
        )

    # 1. Open allowed application (Chrome)
    def test_1_open_allowed_application_chrome(self):
        res = self.controller.open_application("chrome")
        self.assertTrue(res.success)
        self.assertEqual(res.action, "OPEN")
        self.assertEqual(res.application_name, "Chrome")
        self.assertTrue(res.executed)

    # 2. Open allowed application (VS Code)
    def test_2_open_allowed_application_vscode(self):
        res = self.controller.open_application("VS Code")
        self.assertTrue(res.success)
        self.assertEqual(res.action, "OPEN")
        self.assertEqual(res.application_name, "VS Code")

    # 3. Open allowed application (Calculator)
    def test_3_open_allowed_application_calculator(self):
        res = self.controller.open_application("calc")
        self.assertTrue(res.success)
        self.assertEqual(res.action, "OPEN")
        self.assertEqual(res.application_name, "Calculator")

    # 4. Close allowed application
    def test_4_close_allowed_application(self):
        res = self.controller.close_application("chrome")
        self.assertTrue(res.success)
        self.assertEqual(res.action, "CLOSE")
        self.assertEqual(res.application_name, "Chrome")

    # 5. Open unknown application
    def test_5_open_unknown_application_rejected(self):
        res = self.controller.open_application("random-unapproved-app")
        self.assertFalse(res.success)
        self.assertFalse(res.executed)
        self.assertEqual(res.error, "UNAPPROVED_APPLICATION")

    # 6. Disabled controller
    def test_6_disabled_controller_rejects(self):
        ctrl = ApplicationController(
            registry=self.registry,
            config={"enabled": False, "real_actions_enabled": False},
        )
        res = ctrl.open_application("chrome")
        self.assertFalse(res.success)

    # 7. Application unavailable
    def test_7_application_unavailable_handling(self):
        ctrl = ApplicationController(
            registry=self.registry,
            config={"enabled": True, "real_actions_enabled": False},
            availability_checker=lambda app: False,  # Simulate app not installed
        )
        res = ctrl.open_application("chrome")
        self.assertFalse(res.success)
        self.assertFalse(res.executed)
        self.assertIn("unavailable", res.message.lower())

    # 8. Platform mismatch
    def test_8_platform_mismatch_handling(self):
        app_linux = ApplicationDefinition(
            name="LinuxApp",
            launch_identifier="linuxapp",
            close_identifier="linuxapp",
            platform="linux",
        )
        self.registry.register(app_linux)
        res = self.controller.open_application("LinuxApp")
        self.assertFalse(res.success)
        self.assertEqual(res.error, "PLATFORM_MISMATCH")

    # 9. ActionExecutor OPEN_APPLICATION success
    def test_9_action_executor_open_application_success(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="OPEN_APPLICATION")
        act_res = self.action_executor.execute(val_res, parameters={"application": "Chrome"})
        self.assertTrue(act_res.success)
        self.assertTrue(act_res.executed)
        self.assertEqual(act_res.action, "OPEN_APPLICATION")

    # 10. ActionExecutor OPEN_APPLICATION missing parameter
    def test_10_action_executor_open_application_missing_parameter(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="OPEN_APPLICATION")
        act_res = self.action_executor.execute(val_res, parameters={})
        self.assertFalse(act_res.success)
        self.assertFalse(act_res.executed)
        self.assertIn("MISSING_PARAMETER", act_res.message)

    # 11. ActionExecutor CLOSE_APPLICATION success
    def test_11_action_executor_close_application_success(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="CLOSE_APPLICATION")
        act_res = self.action_executor.execute(val_res, parameters={"application": "VS Code"})
        self.assertTrue(act_res.success)
        self.assertTrue(act_res.executed)
        self.assertEqual(act_res.action, "CLOSE_APPLICATION")

    # 12. ActionExecutor CLOSE_APPLICATION missing parameter
    def test_12_action_executor_close_application_missing_parameter(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="CLOSE_APPLICATION")
        act_res = self.action_executor.execute(val_res, parameters={})
        self.assertFalse(act_res.success)
        self.assertFalse(act_res.executed)
        self.assertIn("MISSING_PARAMETER", act_res.message)

    # 13. CLOSE_APPLICATION requires confirmation in TaskExecutor flow
    def test_13_close_application_requires_confirmation(self):
        plan = TaskPlan(plan_id="plan_close_1", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.CLOSE_APPLICATION.value,
            target="Chrome",
            parameters={"application": "Chrome"},
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        # Without confirmation, execution must pause with WAITING_CONFIRMATION
        res_unconf = self.task_executor.execute_plan(plan, self.owner)
        self.assertFalse(res_unconf.success)
        self.assertEqual(res_unconf.state, ExecutionState.WAITING_CONFIRMATION.value)

    # 14. User rejects CLOSE_APPLICATION confirmation
    def test_14_user_rejects_close_application_confirmation(self):
        plan = TaskPlan(plan_id="plan_close_2", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.CLOSE_APPLICATION.value,
            target="Chrome",
            parameters={"application": "Chrome"},
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.reject_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.task_executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.WAITING_CONFIRMATION.value)

    # 15. User approves CLOSE_APPLICATION confirmation
    def test_15_user_approves_close_application_confirmation(self):
        plan = TaskPlan(plan_id="plan_close_3", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.CLOSE_APPLICATION.value,
            target="Chrome",
            parameters={"application": "Chrome"},
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.approve_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.task_executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ExecutionState.COMPLETED.value)

    # 16. Unauthorized user blocked from OPEN_APPLICATION if role restricted
    def test_16_unauthorized_user_blocked(self):
        guest = User(user_id="guest_1", display_name="Guest User", role=UserRole.GUEST)
        plan = TaskPlan(plan_id="plan_guest", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.OPEN_APPLICATION.value,
            target="Chrome",
            parameters={"application": "Chrome"},
        ))

        res = self.task_executor.execute_plan(plan, guest)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 17. Safety gate blocks invalid OPEN_APPLICATION (missing target)
    def test_17_safety_gate_blocks_invalid_open_application(self):
        plan = TaskPlan(plan_id="plan_no_target", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.OPEN_APPLICATION.value,
            target="",
            parameters={},
        ))

        val_res = self.safety_gate.validate(plan)
        self.assertFalse(val_res.is_valid)

        res = self.task_executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 18. ActionExecutor exception handling
    def test_18_action_executor_exception_handling(self):
        mock_ctrl = MagicMock(spec=ApplicationController)
        mock_ctrl.open_application.side_effect = RuntimeError("Controller internal error")
        act_exec = ActionExecutor(
            config={"enabled": True},
            application_controller=mock_ctrl,
        )

        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="OPEN_APPLICATION")
        act_res = act_exec.execute(val_res, parameters={"application": "Notepad"})
        self.assertFalse(act_res.success)
        self.assertIn("error", act_res.message.lower())

    # 19. Controller handles unexpected exception without crashing system
    def test_19_controller_exception_handling(self):
        ctrl = ApplicationController(
            registry=self.registry,
            config={"enabled": True, "real_actions_enabled": True},
        )
        ctrl._launch_os_application = MagicMock(side_effect=RuntimeError("OS error"))
        res = ctrl.open_application("chrome")
        self.assertFalse(res.success)
        self.assertFalse(res.executed)

    # 20. Static AST Security Verification
    def test_20_no_forbidden_imports_or_calls(self):
        import application.application_controller
        import application.application_definition
        import application.application_registry
        import application.application_result

        forbidden_modules = {"subprocess", "eval", "exec", "os.system"}
        modules_to_check = [
            application.application_definition,
            application.application_registry,
            application.application_result,
            application.application_controller,
        ]

        for mod in modules_to_check:
            source = inspect.getsource(mod)
            tree = ast.parse(source)

            for node in ast.walk(tree):
                # Check import subprocess
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotEqual(alias.name.split('.')[0], "subprocess", f"Forbidden import 'subprocess' in {mod.__name__}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.assertNotEqual(node.module.split('.')[0], "subprocess", f"Forbidden import 'subprocess' in {mod.__name__}")

                # Check os.system attribute calls
                elif isinstance(node, ast.Attribute):
                    if isinstance(node.value, ast.Name) and node.value.id == "os" and node.attr == "system":
                        self.fail(f"Forbidden call 'os.system' found in {mod.__name__}")

                # Check eval / exec calls
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                        self.fail(f"Forbidden call '{node.func.id}' found in {mod.__name__}")


if __name__ == "__main__":
    unittest.main()
