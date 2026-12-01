"""
Comprehensive unit test suite for ConfirmationManager (Part 18).
Verifies confirmation lifecycle, plan fingerprinting, user binding, expiration timeouts,
replay protection, safety gate enforcement, and forbidden import safety rules.
"""

import ast
import inspect
import sys
import unittest
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from confirmation.confirmation_request import calculate_plan_fingerprint
from confirmation.confirmation_state import ConfirmationState
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep


class TestConfirmationManager(unittest.TestCase):
    """
    Test suite for ConfirmationManager.
    """

    def setUp(self):
        self.mock_clock = 1000.0
        self.conf_mgr = ConfirmationManager(timeout_seconds=30.0, time_provider=lambda: self.mock_clock)
        self.owner = User(user_id="u_owner", display_name="Owner User", role=UserRole.OWNER)
        self.user_b = User(user_id="u_other", display_name="User B", role=UserRole.AUTHORIZED_USER)

    def _make_download_plan(self) -> TaskPlan:
        plan = TaskPlan(plan_id="p_dl", original_request="download report.pdf", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="report.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
        return plan

    def _make_screenshot_plan(self) -> TaskPlan:
        plan = TaskPlan(plan_id="p_ss", original_request="take screenshot", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.TAKE_SCREENSHOT.value, risk_level=RiskLevel.LOW_RISK.value))
        return plan

    def test_valid_plan_creates_confirmation_request(self):
        plan = self._make_download_plan()
        req, res = self.conf_mgr.request_confirmation(plan, self.owner)
        self.assertIsNotNone(req)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ConfirmationState.PENDING.value)
        self.assertTrue(res.requires_confirmation)
        self.assertEqual(req.user_id, "u_owner")
        self.assertEqual(req.plan_id, "p_dl")

    def test_invalid_plan_cannot_create_confirmation(self):
        plan = TaskPlan(plan_id="p_inv", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent="DO_MAGIC"))  # Unknown intent
        req, res = self.conf_mgr.request_confirmation(plan, self.owner)
        self.assertIsNone(req)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ConfirmationState.INVALID.value)

    def test_non_confirmation_plan_returns_none_state(self):
        plan = self._make_screenshot_plan()
        req, res = self.conf_mgr.request_confirmation(plan, self.owner)
        self.assertIsNone(req)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ConfirmationState.NONE.value)
        self.assertFalse(res.requires_confirmation)

    def test_correct_user_approval_succeeds(self):
        plan = self._make_download_plan()
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        res = self.conf_mgr.approve_confirmation(req.confirmation_id, "u_owner", plan)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ConfirmationState.APPROVED.value)

    def test_wrong_user_approval_rejected(self):
        plan = self._make_download_plan()
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        # User B attempts to approve Owner's confirmation
        res = self.conf_mgr.approve_confirmation(req.confirmation_id, "u_other", plan)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ConfirmationState.INVALID.value)
        self.assertIn("User Binding Mismatch", res.reason)

    def test_modified_plan_fingerprint_rejected(self):
        plan = self._make_download_plan()
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)

        # Modify plan target after confirmation request created
        modified_plan = self._make_download_plan()
        modified_plan.steps[0].target = "malicious_file.exe"

        res = self.conf_mgr.approve_confirmation(req.confirmation_id, "u_owner", modified_plan)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ConfirmationState.INVALID.value)
        self.assertIn("Fingerprint Mismatch", res.reason)

    def test_expired_confirmation_rejected(self):
        plan = self._make_download_plan()
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)

        # Advance clock past timeout (30s)
        self.mock_clock = 1035.0

        res = self.conf_mgr.approve_confirmation(req.confirmation_id, "u_owner", plan)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ConfirmationState.EXPIRED.value)
        self.assertIn("expired", res.reason.lower())

    def test_user_rejection(self):
        plan = self._make_download_plan()
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        res = self.conf_mgr.reject_confirmation(req.confirmation_id, "u_owner", plan)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ConfirmationState.REJECTED.value)

    def test_replay_protection_prevents_reusing_approval(self):
        plan = self._make_download_plan()
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)

        # First approval -> success
        res1 = self.conf_mgr.approve_confirmation(req.confirmation_id, "u_owner", plan)
        self.assertTrue(res1.success)

        # Replay attempt -> fails
        res2 = self.conf_mgr.approve_confirmation(req.confirmation_id, "u_owner", plan)
        self.assertFalse(res2.success)
        self.assertEqual(res2.state, ConfirmationState.INVALID.value)
        self.assertIn("Replay Protection", res2.reason)

    def test_process_user_response_parsing(self):
        plan = self._make_download_plan()
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)

        # Process explicit "yes"
        res = self.conf_mgr.process_user_response("yes please", "u_owner", plan)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ConfirmationState.APPROVED.value)

    def test_ambiguous_user_response_holds_pending(self):
        plan = self._make_download_plan()
        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)

        res = self.conf_mgr.process_user_response("maybe later", "u_owner", plan)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ConfirmationState.PENDING.value)
        self.assertIn("ambiguous", res.reason.lower())

    def test_high_risk_plan_requires_confirmation(self):
        plan = TaskPlan(plan_id="p_shut", original_request="shutdown computer", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, risk_level=RiskLevel.HIGH_RISK.value))

        req, res = self.conf_mgr.request_confirmation(plan, self.owner)
        self.assertIsNotNone(req)
        self.assertEqual(res.state, ConfirmationState.PENDING.value)
        self.assertIn("high-risk", req.summary.lower())

    def test_forbidden_imports_in_confirmation_package(self):
        import confirmation.confirmation_manager
        import confirmation.confirmation_parser
        import confirmation.confirmation_request
        import confirmation.confirmation_result
        import confirmation.confirmation_state

        forbidden = {"pyautogui", "subprocess", "webbrowser"}
        modules = [
            confirmation.confirmation_manager,
            confirmation.confirmation_parser,
            confirmation.confirmation_request,
            confirmation.confirmation_result,
            confirmation.confirmation_state,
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
