"""
Demo script for Part 21 — JARVIS Controlled Browser Automation.
Demonstrates browser resolution, search execution, URL validation & scheme rejection,
session navigation, tab controls, authorization gating, and confirmation requirements.
SAFE BY DEFAULT — OPERATES IN SIMULATED DRY-RUN MODE WITHOUT LAUNCHING REAL BROWSER PROCESSES.
"""

from action.action_executor import ActionExecutor
from application.application_controller import ApplicationController
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from browser.browser_controller import BrowserController, validate_and_normalize_url
from browser.browser_registry import BrowserRegistry
from confirmation.confirmation_manager import ConfirmationManager
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.validation_result import ValidationResult


def run_demo() -> None:
    print("=" * 80)
    print("     JARVIS DEMO: PART 21 — CONTROLLED BROWSER AUTOMATION")
    print("=" * 80)

    # 1. Initialize Registry and Controller in dry-run simulated mode
    b_registry = BrowserRegistry(populate_defaults=True)
    b_controller = BrowserController(
        registry=b_registry,
        config={"enabled": True, "real_actions_enabled": False, "default_browser": "Chrome"},
    )
    app_controller = ApplicationController(
        config={"enabled": True, "real_actions_enabled": False},
        availability_checker=lambda app: True,
    )
    action_executor = ActionExecutor(
        config={"enabled": True},
        application_controller=app_controller,
        browser_controller=b_controller,
    )
    safety_gate = PlanSafetyGate()
    authz_mgr = AuthorizationManager()

    auth_mgr = AuthenticationManager(min_confidence=0.70)
    auth_mgr.register_owner("owner_1", "JARVIS Owner", {"token": "secret_token"})
    auth_mgr.authenticate({"user_id": "owner_1", "token": "secret_token", "simulated_confidence": 0.95})
    owner = auth_mgr.get_current_user()

    guest = User(user_id="guest_1", display_name="Guest User", role=UserRole.GUEST)
    conf_mgr = ConfirmationManager(timeout_seconds=30.0)

    task_executor = TaskExecutor(
        action_executor=action_executor,
        plan_safety_gate=safety_gate,
        authorization_manager=authz_mgr,
        confirmation_manager=conf_mgr,
    )

    # Demo 1: Resolve Chrome Alias
    print("\n--- DEMO 1: Resolve Browser Alias (Chrome) ---")
    query_chrome = "google chrome"
    b_chrome = b_registry.resolve(query_chrome)
    if b_chrome:
        print(f"[OK] Alias '{query_chrome}' resolved to Canonical Name: '{b_chrome.name}'")
        print(f"     Engine: '{b_chrome.browser_type}', Headless Support: {b_chrome.supports_headless}")

    # Demo 2: Open Chrome
    print("\n--- DEMO 2: Open Chrome Browser ---")
    res_open = b_controller.open_browser("Chrome")
    print(f"[OK] Open Result: success={res_open.success}, executed={res_open.executed}, url='{res_open.url}'")

    # Demo 3: Search for Java Spring Boot tutorials
    print("\n--- DEMO 3: Search for Java Spring Boot Tutorials ---")
    val_search = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="SEARCH")
    act_search = action_executor.execute(val_search, parameters={"query": "Java Spring Boot tutorials"})
    print(f"[OK] Search Result: success={act_search.success}, executed={act_search.executed}")
    print(f"     Message: '{act_search.message}'")

    # Demo 4: Navigate to HTTPS URL
    print("\n--- DEMO 4: Navigate to HTTPS URL ---")
    val_url = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="OPEN_URL")
    act_url = action_executor.execute(val_url, target="https://example.com")
    print(f"[OK] Navigate Result: success={act_url.success}, message='{act_url.message}'")

    # Demo 5: Go Back
    print("\n--- DEMO 5: Session Go Back ---")
    val_back = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="GO_BACK")
    act_back = action_executor.execute(val_back)
    print(f"[OK] Back Result: success={act_back.success}, message='{act_back.message}'")

    # Demo 6: Go Forward
    print("\n--- DEMO 6: Session Go Forward ---")
    val_fwd = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="GO_FORWARD")
    act_fwd = action_executor.execute(val_fwd)
    print(f"[OK] Forward Result: success={act_fwd.success}, message='{act_fwd.message}'")

    # Demo 7: Refresh Page
    print("\n--- DEMO 7: Refresh Page ---")
    val_ref = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="REFRESH")
    act_ref = action_executor.execute(val_ref)
    print(f"[OK] Refresh Result: success={act_ref.success}, message='{act_ref.message}'")

    # Demo 8: Open New Tab
    print("\n--- DEMO 8: Open New Tab ---")
    val_tab = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="NEW_TAB")
    act_tab = action_executor.execute(val_tab, target="https://example.org")
    print(f"[OK] New Tab Result: success={act_tab.success}, message='{act_tab.message}'")

    # Demo 9: Close Tab
    print("\n--- DEMO 9: Close Tab ---")
    val_close_t = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="CLOSE_TAB")
    act_close_t = action_executor.execute(val_close_t)
    print(f"[OK] Close Tab Result: success={act_close_t.success}, message='{act_close_t.message}'")

    # Demo 10: Close Browser
    print("\n--- DEMO 10: Close Browser ---")
    res_cb = b_controller.close_browser()
    print(f"[OK] Close Browser Result: success={res_cb.success}, message='{res_cb.message}'")

    # Demo 11: Invalid URL & Scheme Rejection
    print("\n--- DEMO 11: Invalid URL & Scheme Rejection ---")
    for bad_url in ["javascript:alert(1)", "file:///C:/Secret.txt", "data:text/html,hack"]:
        valid, norm, err = validate_and_normalize_url(bad_url)
        print(f"[OK] Rejected Bad URL '{bad_url}': valid={valid}, error='{err}'")

    # Demo 12: Unsupported Browser Rejection
    print("\n--- DEMO 12: Unsupported Browser Rejection ---")
    res_unapp = b_controller.open_browser("secret-browser")
    print(f"[OK] Unapproved Browser Result: success={res_unapp.success}, error='{res_unapp.error}'")

    # Demo 13: No Active Session Handled
    print("\n--- DEMO 13: No Active Session Handled ---")
    res_no_sess = b_controller.back()
    print(f"[OK] Back Without Session Result: success={res_no_sess.success}, error='{res_no_sess.error}'")

    # Demo 14: Authorization Rejection
    print("\n--- DEMO 14: Authorization Rejection for Guest User ---")
    plan_guest = TaskPlan(plan_id="plan_guest_nav", status="READY")
    plan_guest.add_step(TaskStep(
        step_id="step_guest_url",
        order=1,
        intent=AssistantIntent.OPEN_URL.value,
        target="https://example.com",
        parameters={"url": "https://example.com"},
    ))
    res_guest = task_executor.execute_plan(plan_guest, guest)
    print(f"[OK] Guest User Navigation State: '{res_guest.state}' (success={res_guest.success})")

    # Demo 15: Confirmation Requirement for Closing Browser
    print("\n--- DEMO 15: Confirmation Requirement for Closing Browser ---")
    b_controller.open_browser("Chrome")
    plan_close_b = TaskPlan(plan_id="plan_close_b_demo", status="READY")
    plan_close_b.add_step(TaskStep(
        step_id="step_cb",
        order=1,
        intent=AssistantIntent.CLOSE_BROWSER.value,
        risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
    ))
    req, _ = conf_mgr.request_confirmation(plan_close_b, owner)
    conf_mgr.approve_confirmation(req.confirmation_id, owner.user_id, plan_close_b)
    res_conf_close = task_executor.execute_plan(plan_close_b, owner, confirmation_id=req.confirmation_id)
    print(f"[OK] Approved Close Browser Execution State: '{res_conf_close.state}' (success={res_conf_close.success})")

    print("\n" + "=" * 80)
    print("     JARVIS PART 21 DEMO COMPLETED SUCCESSFULLY")
    print("=" * 80)


if __name__ == "__main__":
    run_demo()
