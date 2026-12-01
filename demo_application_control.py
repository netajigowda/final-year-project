"""
Demo script for Part 20 — JARVIS Application Control.
Demonstrates safe application resolution, allowlist enforcement, ActionExecutor integration,
availability checks, confirmation gating for application closing, and authorization checks.
SAFE BY DEFAULT — OPERATES IN SIMULATED DRY-RUN MODE WITHOUT LAUNCHING REAL EXECUTABLES.
"""

from action.action_executor import ActionExecutor
from application.application_controller import ApplicationController
from application.application_registry import ApplicationRegistry
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.validation_result import ValidationResult


def run_demo() -> None:
    print("=" * 80)
    print("     JARVIS DEMO: PART 20 — APPLICATION CONTROL")
    print("=" * 80)

    # 1. Initialize Registry and Controller in dry-run mode
    registry = ApplicationRegistry(populate_defaults=True)
    controller = ApplicationController(
        registry=registry,
        config={"enabled": True, "real_actions_enabled": False},
        availability_checker=lambda app: app.name != "Firefox",  # Firefox simulated unavailable
    )
    action_executor = ActionExecutor(
        config={"enabled": True},
        application_controller=controller,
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

    # Demo 1: Resolve Chrome alias
    print("\n--- DEMO 1: Resolve Chrome Alias ---")
    query_chrome = "google chrome"
    app_chrome = registry.resolve(query_chrome)
    if app_chrome:
        print(f"[OK] Alias '{query_chrome}' resolved to Canonical Name: '{app_chrome.name}'")
        print(f"     Launch ID: '{app_chrome.launch_identifier}', Close ID: '{app_chrome.close_identifier}'")

    # Demo 2: Open Chrome through ActionExecutor
    print("\n--- DEMO 2: Open Chrome through ActionExecutor ---")
    val_chrome = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="OPEN_APPLICATION")
    act_chrome = action_executor.execute(val_chrome, parameters={"application": "Chrome"})
    print(f"[OK] ActionResult: success={act_chrome.success}, executed={act_chrome.executed}, message='{act_chrome.message}'")

    # Demo 3: Resolve VS Code alias
    print("\n--- DEMO 3: Resolve VS Code Alias ---")
    query_vscode = "visual studio code"
    app_vscode = registry.resolve(query_vscode)
    if app_vscode:
        print(f"[OK] Alias '{query_vscode}' resolved to Canonical Name: '{app_vscode.name}'")
        print(f"     Launch ID: '{app_vscode.launch_identifier}', Close ID: '{app_vscode.close_identifier}'")

    # Demo 4: Attempt unavailable application (Firefox)
    print("\n--- DEMO 4: Attempt Unavailable Application (Firefox) ---")
    res_firefox = controller.open_application("Firefox")
    print(f"[OK] Firefox Open Result: success={res_firefox.success}, executed={res_firefox.executed}")
    print(f"     Status Message: '{res_firefox.message}'")

    # Demo 5: Attempt unapproved application
    print("\n--- DEMO 5: Attempt Unapproved Application ---")
    res_unapproved = controller.open_application("secret-unapproved-exe")
    print(f"[OK] Unapproved App Result: success={res_unapproved.success}, error='{res_unapproved.error}'")
    print(f"     Status Message: '{res_unapproved.message}'")

    # Demo 6: Close Chrome requiring confirmation
    print("\n--- DEMO 6: Close Chrome Requiring Confirmation ---")
    plan_close = TaskPlan(plan_id="plan_demo_close", status="READY")
    plan_close.add_step(TaskStep(
        step_id="step_close_chrome",
        order=1,
        intent=AssistantIntent.CLOSE_APPLICATION.value,
        target="Chrome",
        parameters={"application": "Chrome"},
        risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
    ))
    res_unconf = task_executor.execute_plan(plan_close, owner)
    print(f"[OK] Unconfirmed Execution State: '{res_unconf.state}' (success={res_unconf.success})")

    # Demo 7: User rejects confirmation
    print("\n--- DEMO 7: User Rejects Confirmation ---")
    req_rej, _ = conf_mgr.request_confirmation(plan_close, owner)
    conf_mgr.reject_confirmation(req_rej.confirmation_id, owner.user_id, plan_close)
    res_rejected = task_executor.execute_plan(plan_close, owner, confirmation_id=req_rej.confirmation_id)
    print(f"[OK] Rejected Execution State: '{res_rejected.state}' (success={res_rejected.success})")

    # Demo 8: User approves confirmation
    print("\n--- DEMO 8: User Approves Confirmation ---")
    req_appr, _ = conf_mgr.request_confirmation(plan_close, owner)
    conf_mgr.approve_confirmation(req_appr.confirmation_id, owner.user_id, plan_close)
    res_approved = task_executor.execute_plan(plan_close, owner, confirmation_id=req_appr.confirmation_id)
    print(f"[OK] Approved Execution State: '{res_approved.state}' (success={res_approved.success})")

    # Demo 9: Unauthorized User Blocked
    print("\n--- DEMO 9: Unauthorized User Blocked ---")
    plan_open_chrome = TaskPlan(plan_id="plan_guest_open", status="READY")
    plan_open_chrome.add_step(TaskStep(
        step_id="step_guest_chrome",
        order=1,
        intent=AssistantIntent.OPEN_APPLICATION.value,
        target="Chrome",
        parameters={"application": "Chrome"},
    ))
    res_guest = task_executor.execute_plan(plan_open_chrome, guest)
    print(f"[OK] Guest User Execution State: '{res_guest.state}' (success={res_guest.success})")

    print("\n" + "=" * 80)
    print("     JARVIS PART 20 DEMO COMPLETED SUCCESSFULLY")
    print("=" * 80)


if __name__ == "__main__":
    run_demo()
