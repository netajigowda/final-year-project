"""
Comprehensive unit test suite for TaskExecutor (Part 19).
Verifies execution readiness, pipeline stages, dependency enforcement, short-circuit failure handling,
cancellation, emergency stop, duplicate execution protection, and forbidden import safety.
"""

import ast
import inspect
import sys
import unittest
from unittest.mock import MagicMock
from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from confirmation.confirmation_state import ConfirmationState
from execution.execution_result import ExecutionResult
from execution.execution_state import ExecutionState
from execution.execution_verifier import ExecutionVerifier, VerificationResult
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate


class TestTaskExecutor(unittest.TestCase):
    """
    Test suite for TaskExecutor.
    """

    def setUp(self):
        self.mock_action_executor = MagicMock(spec=ActionExecutor)
        # Default mock action executor returns success for supported action
        self.mock_action_executor.execute.return_value = ActionResult(
            success=True, action="SCROLL_DOWN", executed=True, message="Executed SCROLL_DOWN"
        )

        self.plan_safety_gate = PlanSafetyGate()
        self.authz_mgr = AuthorizationManager()

        self.auth_mgr = AuthenticationManager(min_confidence=0.70)
        self.auth_mgr.register_owner("u_owner", "Owner User", {"token": "secret"})
        self.auth_mgr.authenticate({"user_id": "u_owner", "token": "secret", "simulated_confidence": 0.95})
        self.owner = self.auth_mgr.get_current_user()

        self.conf_mgr = ConfirmationManager(timeout_seconds=30.0)

        self.verifier = ExecutionVerifier()

        self.executor = TaskExecutor(
            action_executor=self.mock_action_executor,
            plan_safety_gate=self.plan_safety_gate,
            authorization_manager=self.authz_mgr,
            confirmation_manager=self.conf_mgr,
            execution_verifier=self.verifier,
        )

    # 1. None plan
    def test_1_none_plan_rejected(self):
        res = self.executor.execute_plan(None, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 2. Empty plan
    def test_2_empty_plan_rejected(self):
        plan = TaskPlan(plan_id="p_empty")
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 3. Invalid plan
    def test_3_invalid_plan_rejected(self):
        plan = TaskPlan(plan_id="p_inv")
        plan.add_step(TaskStep(step_id="s1", order=1, intent="UNKNOWN_MAGIC"))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 4. Blocked safety plan
    def test_4_blocked_safety_plan(self):
        plan = TaskPlan(plan_id="p_blk", status="BLOCKED", blocked_reason="Safety policy")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 5. Unauthorized user
    def test_5_unauthorized_user_rejected(self):
        plan = TaskPlan(plan_id="p_authz", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        guest = User(user_id="u_guest", display_name="Guest", role=UserRole.GUEST)
        # Attempt prohibited action for guest
        plan.steps[0].intent = AssistantIntent.OPEN_APPLICATION.value
        res = self.executor.execute_plan(plan, guest)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 6. Confirmation required (without confirmation)
    def test_6_confirmation_required_pauses(self):
        plan = TaskPlan(plan_id="p_conf", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="doc.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.WAITING_CONFIRMATION.value)

    # 7. Confirmation rejected
    def test_7_confirmation_rejected(self):
        plan = TaskPlan(plan_id="p_conf7", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="doc.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.reject_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.WAITING_CONFIRMATION.value)

    # 8. Confirmation approved
    def test_8_confirmation_approved_proceeds(self):
        plan = TaskPlan(plan_id="p_conf8", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.approve_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ExecutionState.COMPLETED.value)

    # 9. Single supported step success
    def test_9_single_supported_step_success(self):
        plan = TaskPlan(plan_id="p9", original_request="scroll down", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, risk_level=RiskLevel.SAFE.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ExecutionState.COMPLETED.value)
        self.assertEqual(res.completed_steps, 1)

    # 10. Single step failure
    def test_10_single_step_failure(self):
        self.mock_action_executor.execute.return_value = ActionResult(
            success=False, action="SCROLL_DOWN", executed=False, message="Action disabled"
        )
        plan = TaskPlan(plan_id="p10", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.FAILED.value)

    # 11. Verification success
    def test_11_verification_success(self):
        plan = TaskPlan(plan_id="p11", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertTrue(res.step_results[0].verified)

    # 12. Verification failure
    def test_12_verification_failure(self):
        mock_verifier = MagicMock(spec=ExecutionVerifier)
        mock_verifier.verify.return_value = VerificationResult(verified=False, status="FAILED", message="Verification failed")
        exec_v = TaskExecutor(
            action_executor=self.mock_action_executor,
            plan_safety_gate=self.plan_safety_gate,
            authorization_manager=self.authz_mgr,
            confirmation_manager=self.conf_mgr,
            execution_verifier=mock_verifier,
        )
        plan = TaskPlan(plan_id="p12", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = exec_v.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.FAILED.value)

    # 13. Multi-step success
    def test_13_multi_step_success(self):
        plan = TaskPlan(plan_id="p13", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        plan.add_step(TaskStep(step_id="s2", order=2, intent=AssistantIntent.CLICK.value, dependencies=["s1"]))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertTrue(res.success)
        self.assertEqual(res.completed_steps, 2)

    # 14. Step 1 failure stops step 2
    def test_14_step_1_failure_stops_step_2(self):
        self.mock_action_executor.execute.return_value = ActionResult(
            success=False, action="SCROLL_DOWN", executed=False, message="Hardware error"
        )
        plan = TaskPlan(plan_id="p14", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        plan.add_step(TaskStep(step_id="s2", order=2, intent=AssistantIntent.CLICK.value, dependencies=["s1"]))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.FAILED.value)
        self.assertEqual(len(res.step_results), 1)  # Step 2 never ran!

    # 15. Dependency failure
    def test_15_dependency_failure(self):
        # Step 1 succeeds, Step 2 fails, Step 3 depends on Step 2
        def side_effect(val_res, *args, **kwargs):
            if val_res.intent == "SCROLL_DOWN":
                return ActionResult(success=True, action="SCROLL_DOWN", executed=True, message="OK")
            return ActionResult(success=False, action="RIGHT_CLICK", executed=False, message="Fail")

        self.mock_action_executor.execute.side_effect = side_effect
        plan = TaskPlan(plan_id="p15", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        plan.add_step(TaskStep(step_id="s2", order=2, intent=AssistantIntent.RIGHT_CLICK.value, dependencies=["s1"]))
        plan.add_step(TaskStep(step_id="s3", order=3, intent=AssistantIntent.CLICK.value, dependencies=["s2"]))

        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.PARTIALLY_COMPLETED.value)
        self.assertEqual(res.completed_steps, 1)


    # 16. Invalid dependency
    def test_16_invalid_dependency(self):
        plan = TaskPlan(plan_id="p16", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, dependencies=["step_99"]))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 17. Cancelled execution
    def test_17_cancelled_execution(self):
        self.executor.cancel()
        plan = TaskPlan(plan_id="p17", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.CANCELLED.value)

    # 18. Emergency stop
    def test_18_emergency_stop(self):
        self.executor.emergency_stop()
        plan = TaskPlan(plan_id="p18", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.EMERGENCY_STOPPED.value)

    # 19. Duplicate execution
    def test_19_duplicate_execution(self):
        plan = TaskPlan(plan_id="p19", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res1 = self.executor.execute_plan(plan, self.owner)
        self.assertTrue(res1.success)

        # Re-run same plan without reset
        res2 = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res2.success)
        self.assertEqual(res2.state, ExecutionState.BLOCKED.value)

    # 20. Already completed plan reset
    def test_20_already_completed_plan_reset(self):
        plan = TaskPlan(plan_id="p20", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        self.executor.execute_plan(plan, self.owner)
        self.executor.reset_execution_session("p20")
        res2 = self.executor.execute_plan(plan, self.owner)
        self.assertTrue(res2.success)

    # 21. Unsupported intent
    def test_21_unsupported_intent(self):
        # ActionExecutor returns failure for unsupported intent
        self.mock_action_executor.execute.return_value = ActionResult(
            success=False, action="OPEN_APPLICATION", executed=False, message="Action 'OPEN_APPLICATION' is not supported by ActionExecutor."
        )
        plan = TaskPlan(plan_id="p21", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target="Chrome"))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.FAILED.value)

    # 22. SEARCH unsupported behavior
    def test_22_search_unsupported_behavior(self):
        self.mock_action_executor.execute.return_value = ActionResult(
            success=False, action="SEARCH", executed=False, message="SEARCH is not executable by current ActionExecutor."
        )
        plan = TaskPlan(plan_id="p22", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SEARCH.value, parameters={"query": "java"}))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.FAILED.value)

    # 23. STOP_CONTROL
    def test_23_stop_control_execution(self):
        plan = TaskPlan(plan_id="p23", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.STOP_CONTROL.value))
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.approve_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ExecutionState.COMPLETED.value)

    # 24. Partial completion
    def test_24_partial_completion(self):
        def side_effect(val_res, *args, **kwargs):
            if val_res.intent == "SCROLL_DOWN":
                return ActionResult(success=True, action="SCROLL_DOWN", executed=True, message="OK")
            return ActionResult(success=False, action="SEARCH", executed=False, message="Unsupported")

        self.mock_action_executor.execute.side_effect = side_effect
        plan = TaskPlan(plan_id="p24", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        plan.add_step(TaskStep(step_id="s2", order=2, intent=AssistantIntent.SEARCH.value, parameters={"query": "java"}, dependencies=["s1"]))

        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.PARTIALLY_COMPLETED.value)
        self.assertEqual(res.completed_steps, 1)


    # 25. Execution result helper methods
    def test_25_execution_result_helper_methods(self):
        res = ExecutionResult(success=True, state=ExecutionState.COMPLETED.value, total_steps=1, completed_steps=1)
        self.assertTrue(res.is_complete())
        self.assertFalse(res.has_failure())

    # 26. State transitions
    def test_26_state_transitions(self):
        plan = TaskPlan(plan_id="p26", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertEqual(res.state, ExecutionState.COMPLETED.value)

    # 27. Action executor exception
    def test_27_action_executor_exception_handled(self):
        self.mock_action_executor.execute.side_effect = RuntimeError("PyAutoGUI error")
        plan = TaskPlan(plan_id="p27", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        with self.assertRaises(RuntimeError):
            self.executor.execute_plan(plan, self.owner)

    # 28. Verifier exception
    def test_28_verifier_exception_handled(self):
        mock_verifier = MagicMock(spec=ExecutionVerifier)
        mock_verifier.verify.side_effect = RuntimeError("Verifier error")
        exec_v = TaskExecutor(action_executor=self.mock_action_executor, execution_verifier=mock_verifier)
        plan = TaskPlan(plan_id="p28", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        with self.assertRaises(RuntimeError):
            exec_v.execute_plan(plan, self.owner)

    # 29. Authorization exception
    def test_29_authorization_exception_handled(self):
        mock_authz = MagicMock(spec=AuthorizationManager)
        mock_authz.is_authorized.side_effect = RuntimeError("Authz error")
        exec_a = TaskExecutor(action_executor=self.mock_action_executor, authorization_manager=mock_authz)
        plan = TaskPlan(plan_id="p29", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        with self.assertRaises(RuntimeError):
            exec_a.execute_plan(plan, self.owner)

    # 30. Confirmation exception
    def test_30_confirmation_exception_handled(self):
        mock_conf = MagicMock(spec=ConfirmationManager)
        mock_conf.validate_confirmation.side_effect = RuntimeError("Conf error")
        exec_c = TaskExecutor(action_executor=self.mock_action_executor, confirmation_manager=mock_conf)
        plan = TaskPlan(plan_id="p30", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="a.txt", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
        with self.assertRaises(RuntimeError):
            exec_c.execute_plan(plan, self.owner, confirmation_id="c1")

    # 31. Malformed TaskStep
    def test_31_malformed_task_step(self):
        plan = TaskPlan(plan_id="p31", status="READY")
        step = TaskStep(step_id="", order=0, intent="INVALID")
        plan.steps.append(step)
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 32. Empty step list
    def test_32_empty_step_list(self):
        plan = TaskPlan(plan_id="p32", steps=[])
        res = self.executor.execute_plan(plan, self.owner)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 33. High-risk without confirmation
    def test_33_high_risk_without_confirmation(self):
        plan = TaskPlan(plan_id="p33", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, risk_level=RiskLevel.HIGH_RISK.value))
        res = self.executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.WAITING_CONFIRMATION.value)

    # 34. High-risk with confirmation
    def test_34_high_risk_with_confirmation(self):
        plan = TaskPlan(plan_id="p34", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, risk_level=RiskLevel.HIGH_RISK.value))
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.approve_confirmation(req.confirmation_id, self.owner.user_id, plan)

        # ActionExecutor returns unsupported for shutdown
        self.mock_action_executor.execute.return_value = ActionResult(
            success=False, action="SYSTEM_SHUTDOWN", executed=False, message="SYSTEM_SHUTDOWN is not supported by ActionExecutor."
        )
        res = self.executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.FAILED.value)

    # 35. No direct OS execution AST test
    def test_35_no_direct_os_execution_in_execution_package(self):
        import execution.execution_result
        import execution.execution_state
        import execution.execution_verifier
        import execution.step_execution_result
        import execution.task_executor

        forbidden = {"pyautogui", "subprocess", "webbrowser"}
        modules = [
            execution.execution_result,
            execution.execution_state,
            execution.execution_verifier,
            execution.step_execution_result,
            execution.task_executor,
        ]
        for mod in modules:
            source = inspect.getsource(mod)
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split('.')[0], forbidden)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.assertNotIn(node.module.split('.')[0], forbidden)


if __name__ == "__main__":
    unittest.main()
