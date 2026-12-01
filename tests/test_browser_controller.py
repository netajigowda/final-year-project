"""
Comprehensive unit test suite for BrowserController and ActionExecutor browser automation integration (Part 21).
Verifies browser session state, URL validation, forbidden scheme rejection, navigation controls,
ActionExecutor integration, confirmation gating, authorization, multi-step search plans,
and static AST security rules.
"""

import ast
import inspect
import unittest
from unittest.mock import MagicMock

from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from application.application_controller import ApplicationController
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from browser.browser_controller import BrowserController, validate_and_normalize_url
from browser.browser_definition import BrowserDefinition
from browser.browser_registry import BrowserRegistry
from browser.browser_result import BrowserResult
from confirmation.confirmation_manager import ConfirmationManager
from execution.execution_state import ExecutionState
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.validation_result import ValidationResult


class TestBrowserController(unittest.TestCase):
    """
    Test suite for BrowserController, URL safety, ActionExecutor browser intents, and TaskExecutor integration.
    """

    def setUp(self):
        self.registry = BrowserRegistry(populate_defaults=True)
        self.controller = BrowserController(
            registry=self.registry,
            config={"enabled": True, "real_actions_enabled": False, "default_browser": "Chrome"},
        )
        self.app_controller = ApplicationController(
            config={"enabled": True, "real_actions_enabled": False},
            availability_checker=lambda app: True,
        )
        self.action_executor = ActionExecutor(
            config={"enabled": True},
            application_controller=self.app_controller,
            browser_controller=self.controller,
        )

        self.safety_gate = PlanSafetyGate()
        self.authz_mgr = AuthorizationManager()

        self.auth_mgr = AuthenticationManager(min_confidence=0.70)
        self.auth_mgr.register_owner("owner_1", "Owner User", {"token": "secret"})
        self.auth_mgr.authenticate({"user_id": "owner_1", "token": "secret", "simulated_confidence": 0.95})
        self.owner = self.auth_mgr.get_current_user()

        self.conf_mgr = ConfirmationManager(timeout_seconds=30.0)

        self.task_executor = TaskExecutor(
            action_executor=self.action_executor,
            plan_safety_gate=self.safety_gate,
            authorization_manager=self.authz_mgr,
            confirmation_manager=self.conf_mgr,
        )

    # 1. URL Validation - Valid HTTPS URL
    def test_01_url_validation_valid_https(self):
        valid, norm, err = validate_and_normalize_url("https://example.com/path?q=1")
        self.assertTrue(valid)
        self.assertEqual(norm, "https://example.com/path?q=1")
        self.assertIsNone(err)

    # 2. URL Validation - Prepend HTTPS to domain
    def test_02_url_validation_prepend_https(self):
        valid, norm, err = validate_and_normalize_url("example.com")
        self.assertTrue(valid)
        self.assertEqual(norm, "https://example.com")

    # 3. URL Validation - Reject javascript:
    def test_03_url_validation_reject_javascript_scheme(self):
        valid, norm, err = validate_and_normalize_url("javascript:alert(1)")
        self.assertFalse(valid)
        self.assertIn("FORBIDDEN_URL_SCHEME", err)

    # 4. URL Validation - Reject file://
    def test_04_url_validation_reject_file_scheme(self):
        valid, norm, err = validate_and_normalize_url("file:///C:/Windows/System32/config")
        self.assertFalse(valid)
        self.assertIn("FORBIDDEN_URL_SCHEME", err)

    # 5. URL Validation - Reject data:
    def test_05_url_validation_reject_data_scheme(self):
        valid, norm, err = validate_and_normalize_url("data:text/html,<h1>hack</h1>")
        self.assertFalse(valid)
        self.assertIn("FORBIDDEN_URL_SCHEME", err)

    # 6. URL Validation - Reject vbscript:
    def test_06_url_validation_reject_vbscript_scheme(self):
        valid, norm, err = validate_and_normalize_url("vbscript:msgbox")
        self.assertFalse(valid)
        self.assertIn("FORBIDDEN_URL_SCHEME", err)

    # 7. URL Validation - Reject unsupported scheme (ftp://)
    def test_07_url_validation_reject_unsupported_scheme(self):
        valid, norm, err = validate_and_normalize_url("ftp://files.example.com")
        self.assertFalse(valid)
        self.assertIn("UNSUPPORTED_URL_SCHEME", err)

    # 8. BrowserController - Open Browser
    def test_08_open_browser_success(self):
        res = self.controller.open_browser("Chrome")
        self.assertTrue(res.success)
        self.assertEqual(res.action, "OPEN")
        self.assertEqual(res.browser_name, "Chrome")
        self.assertTrue(self.controller.is_session_active())

    # 9. BrowserController - Open Unapproved Browser
    def test_09_open_unapproved_browser(self):
        res = self.controller.open_browser("secret-browser")
        self.assertFalse(res.success)
        self.assertEqual(res.error, "UNAPPROVED_BROWSER")

    # 10. BrowserController - Search Query
    def test_10_search_query_success(self):
        res = self.controller.search("Java Spring Boot tutorials")
        self.assertTrue(res.success)
        self.assertEqual(res.action, "SEARCH")
        self.assertEqual(res.query, "Java Spring Boot tutorials")
        self.assertIn("Java+Spring+Boot+tutorials", res.url)

    # 11. BrowserController - Search Empty Query
    def test_11_search_empty_query(self):
        res = self.controller.search("")
        self.assertFalse(res.success)
        self.assertEqual(res.error, "MISSING_QUERY")

    # 12. BrowserController - Navigate URL
    def test_12_navigate_url_success(self):
        res = self.controller.navigate("https://example.com")
        self.assertTrue(res.success)
        self.assertEqual(res.action, "NAVIGATE")
        self.assertEqual(res.url, "https://example.com")

    # 13. BrowserController - Back / Forward / Refresh
    def test_13_back_forward_refresh_flow(self):
        self.controller.open_browser("Chrome", url="https://page1.com")
        self.controller.navigate("https://page2.com")
        self.assertEqual(self.controller.active_url, "https://page2.com")

        res_back = self.controller.back()
        self.assertTrue(res_back.success)
        self.assertEqual(self.controller.active_url, "https://page1.com")

        res_fwd = self.controller.forward()
        self.assertTrue(res_fwd.success)
        self.assertEqual(self.controller.active_url, "https://page2.com")

        res_ref = self.controller.refresh()
        self.assertTrue(res_ref.success)

    # 14. BrowserController - New Tab & Close Tab
    def test_14_new_tab_and_close_tab(self):
        self.controller.open_browser("Chrome", url="https://tab1.com")
        res_tab2 = self.controller.new_tab("https://tab2.com")
        self.assertTrue(res_tab2.success)
        self.assertEqual(self.controller.active_url, "https://tab2.com")

        res_close = self.controller.close_tab()
        self.assertTrue(res_close.success)
        self.assertEqual(self.controller.active_url, "https://tab1.com")

    # 15. BrowserController - Close Browser
    def test_15_close_browser(self):
        self.controller.open_browser("Chrome")
        self.assertTrue(self.controller.is_session_active())
        res_close = self.controller.close_browser()
        self.assertTrue(res_close.success)
        self.assertFalse(self.controller.is_session_active())

    # 16. BrowserController - No active session handling for Back
    def test_16_no_active_session_handling(self):
        res_back = self.controller.back()
        self.assertFalse(res_back.success)
        self.assertEqual(res_back.error, "NO_ACTIVE_SESSION")

    # 17. ActionExecutor - SEARCH Intent
    def test_17_action_executor_search(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="SEARCH")
        act_res = self.action_executor.execute(val_res, parameters={"query": "python tutorials"})
        self.assertTrue(act_res.success)
        self.assertEqual(act_res.action, "SEARCH")
        self.assertTrue(act_res.executed)

    # 18. ActionExecutor - SEARCH Intent Missing Query
    def test_18_action_executor_search_missing_query(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="SEARCH")
        act_res = self.action_executor.execute(val_res, parameters={})
        self.assertFalse(act_res.success)
        self.assertIn("MISSING_PARAMETER", act_res.message)

    # 19. ActionExecutor - OPEN_URL Intent
    def test_19_action_executor_open_url(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="OPEN_URL")
        act_res = self.action_executor.execute(val_res, target="https://example.com")
        self.assertTrue(act_res.success)
        self.assertEqual(act_res.action, "OPEN_URL")

    # 20. ActionExecutor - GO_BACK / GO_FORWARD / REFRESH
    def test_20_action_executor_nav_intents(self):
        self.controller.open_browser("Chrome", url="https://page1.com")
        self.controller.navigate("https://page2.com")

        val_back = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="GO_BACK")
        res_back = self.action_executor.execute(val_back)
        self.assertTrue(res_back.success)

        val_fwd = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="GO_FORWARD")
        res_fwd = self.action_executor.execute(val_fwd)
        self.assertTrue(res_fwd.success)

        val_ref = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="REFRESH")
        res_ref = self.action_executor.execute(val_ref)
        self.assertTrue(res_ref.success)

    # 21. ActionExecutor - NEW_TAB & CLOSE_TAB
    def test_21_action_executor_tab_intents(self):
        self.controller.open_browser("Chrome")
        val_tab = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="NEW_TAB")
        res_tab = self.action_executor.execute(val_tab, target="https://tab2.com")
        self.assertTrue(res_tab.success)

        val_close = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="CLOSE_TAB")
        res_close = self.action_executor.execute(val_close)
        self.assertTrue(res_close.success)

    # 22. TaskExecutor - Multi-Step Search Plan (Step 1 OPEN_APP Chrome, Step 2 SEARCH Java)
    def test_22_multi_step_search_plan(self):
        plan = TaskPlan(plan_id="plan_search_multi", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.OPEN_APPLICATION.value,
            target="Chrome",
            parameters={"application": "Chrome"},
        ))
        plan.add_step(TaskStep(
            step_id="s2",
            order=2,
            intent=AssistantIntent.SEARCH.value,
            target="Java Spring Boot tutorials",
            parameters={"query": "Java Spring Boot tutorials"},
            dependencies=["s1"],
        ))

        res = self.task_executor.execute_plan(plan, self.owner)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ExecutionState.COMPLETED.value)
        self.assertEqual(res.completed_steps, 2)

    # 23. Step 1 Failure Prevents Step 2 Execution
    def test_23_step1_failure_prevents_step2(self):
        plan = TaskPlan(plan_id="plan_fail_step1", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.OPEN_APPLICATION.value,
            target="secret-unapproved-app",
            parameters={"application": "secret-unapproved-app"},
        ))
        plan.add_step(TaskStep(
            step_id="s2",
            order=2,
            intent=AssistantIntent.SEARCH.value,
            target="Java tutorials",
            parameters={"query": "Java tutorials"},
            dependencies=["s1"],
        ))

        res = self.task_executor.execute_plan(plan, self.owner)
        self.assertFalse(res.success)
        self.assertEqual(res.completed_steps, 0)
        self.assertEqual(res.state, ExecutionState.FAILED.value)

    # 24. CLOSE_BROWSER Confirmation Gating
    def test_24_close_browser_requires_confirmation(self):
        plan = TaskPlan(plan_id="plan_close_b", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.CLOSE_BROWSER.value,
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        res_unconf = self.task_executor.execute_plan(plan, self.owner)
        self.assertFalse(res_unconf.success)
        self.assertEqual(res_unconf.state, ExecutionState.WAITING_CONFIRMATION.value)

    # 25. Unauthorized Guest User Blocked
    def test_25_unauthorized_user_blocked(self):
        guest = User(user_id="guest_1", display_name="Guest User", role=UserRole.GUEST)
        plan = TaskPlan(plan_id="plan_guest", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.OPEN_URL.value,
            target="https://example.com",
            parameters={"url": "https://example.com"},
        ))

        res = self.task_executor.execute_plan(plan, guest)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 26. Static AST Security Verification
    def test_26_static_ast_security_checks(self):
        import browser.browser_controller
        import browser.browser_definition
        import browser.browser_registry
        import browser.browser_result

        modules_to_check = [
            browser.browser_definition,
            browser.browser_registry,
            browser.browser_result,
            browser.browser_controller,
        ]

        forbidden_names = {"eval", "exec"}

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

                # Check os.system calls
                elif isinstance(node, ast.Attribute):
                    if isinstance(node.value, ast.Name) and node.value.id == "os" and node.attr == "system":
                        self.fail(f"Forbidden call 'os.system' found in {mod.__name__}")

                # Check eval / exec calls
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id in forbidden_names:
                        self.fail(f"Forbidden call '{node.func.id}' found in {mod.__name__}")

    # 27. Security Verification - No Credential/Cookie Extraction Methods
    def test_27_no_credential_or_cookie_extraction(self):
        forbidden_attributes = [
            "get_cookies", "extract_cookies", "get_passwords",
            "extract_passwords", "steal_profile", "extract_session_tokens"
        ]
        for attr in forbidden_attributes:
            self.assertFalse(hasattr(self.controller, attr), f"Security violation: BrowserController has forbidden method '{attr}'")


if __name__ == "__main__":
    unittest.main()
