"""
Demo Script for Part 23 — JARVIS System Control & Monitoring.
Demonstrates safe read-only system information queries and controlled system-state operations (Lock, Sleep, Restart, Shutdown)
under strict multi-user authentication, authorization, PlanSafetyGate, ConfirmationManager, and TaskExecutor security controls.

STRICT SAFETY GUARANTEE:
THIS DEMO RUNS IN SAFE DRY-RUN MODE (real_actions_enabled = False) BY DEFAULT.
NO ACTUAL SHUTDOWN, RESTART, SLEEP, OR LOCK ACTIONS WILL BE EXECUTED ON THE HOST OS.
"""

import logging
import sys
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from confirmation.confirmation_state import ConfirmationState
from action.action_executor import ActionExecutor
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from system.system_controller import SystemController
from system.system_definition import SystemDefinition, SystemOperation

# Configure logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s | [%(levelname)s] | %(message)s")
logger = logging.getLogger("Part23Demo")


def main():
    print("=" * 80)
    print("      JARVIS PART 23 — SYSTEM CONTROL & MONITORING DEMONSTRATION")
    print("=" * 80)
    print("MODE: SAFE DRY-RUN (real_actions_enabled = False)")
    print("All system-state operations (shutdown, restart, sleep, lock) are simulated.")
    print("=" * 80)
    print()

    # 1. Initialize Core Security & Execution Infrastructure
    auth_mgr = AuthenticationManager()
    authz_mgr = AuthorizationManager()
    safety_gate = PlanSafetyGate()
    conf_mgr = ConfirmationManager(safety_gate=safety_gate)

    # Force SystemController and ActionExecutor to SAFE DRY-RUN mode
    sys_controller = SystemController(config={"real_actions_enabled": False})
    act_executor = ActionExecutor(system_controller=sys_controller)
    task_executor = TaskExecutor(
        action_executor=act_executor,
        plan_safety_gate=safety_gate,
        authorization_manager=authz_mgr,
        confirmation_manager=conf_mgr,
    )

    # Create test users
    owner_user = User(user_id="owner_boss", display_name="Primary Owner", role=UserRole.OWNER, is_active=True)
    guest_user = User(user_id="guest_visitor", display_name="Guest Visitor", role=UserRole.GUEST, is_active=True)

    print("[1] DEMONSTRATING READ-ONLY INFORMATION OPERATIONS:")
    print("-" * 60)

    # Scenario 1: Battery Query
    print("\n--- Scenario 1: Battery Query (GET_BATTERY_STATUS) ---")
    res_batt = sys_controller.execute({"operation": "BATTERY_STATUS"})
    print(f"Result: success={res_batt.success}, message='{res_batt.message}', value={res_batt.value} {res_batt.unit}")

    # Scenario 2: CPU Query
    print("\n--- Scenario 2: CPU Query (GET_CPU_USAGE) ---")
    res_cpu = sys_controller.execute({"operation": "CPU_USAGE"})
    print(f"Result: success={res_cpu.success}, message='{res_cpu.message}', value={res_cpu.value} {res_cpu.unit}")

    # Scenario 3: Memory Query
    print("\n--- Scenario 3: Memory Query (GET_MEMORY_USAGE) ---")
    res_mem = sys_controller.execute({"operation": "MEMORY_USAGE"})
    print(f"Result: success={res_mem.success}, message='{res_mem.message}', value={res_mem.value} {res_mem.unit}")

    # Scenario 4: Disk Query
    print("\n--- Scenario 4: Disk Query (GET_DISK_USAGE) ---")
    res_disk = sys_controller.execute({"operation": "DISK_USAGE"})
    print(f"Result: success={res_disk.success}, message='{res_disk.message}', value={res_disk.value} {res_disk.unit}")

    # Scenario 5: System Information Query
    print("\n--- Scenario 5: System Information (GET_SYSTEM_INFORMATION) ---")
    res_info = sys_controller.execute({"operation": "SYSTEM_INFORMATION"})
    print(f"Result: success={res_info.success}, message='{res_info.message}', value='{res_info.value}'")

    print("\n" + "=" * 80)
    print("[2] DEMONSTRATING HIGH-RISK SYSTEM STATE OPERATIONS & SECURITY GATES:")
    print("=" * 80)

    # Prepare a High-Risk Shutdown Plan
    shutdown_step = TaskStep(
        step_id="step_sys_shutdown",
        order=1,
        intent=AssistantIntent.SYSTEM_SHUTDOWN,
        risk_level=RiskLevel.HIGH_RISK,
        requires_confirmation=True,
    )
    shutdown_plan = TaskPlan(
        plan_id="plan_shutdown_demo",
        original_request="Shut down computer immediately",
        steps=[shutdown_step],
        overall_risk_level=RiskLevel.HIGH_RISK,
        requires_confirmation=True,
    )

    # Scenario 6: Shutdown Request Without Confirmation
    print("\n--- Scenario 6: Shutdown Request Without Confirmation ---")
    exec_no_conf = task_executor.execute_plan(shutdown_plan, authenticated_user=owner_user)
    print(f"Outcome State: {exec_no_conf.state}")
    print(f"Success: {exec_no_conf.success}")
    print(f"Message: {exec_no_conf.message}")
    print(f"Error: {exec_no_conf.error}")

    # Scenario 7: Shutdown Request With User Rejection
    print("\n--- Scenario 7: Shutdown Request With User Rejection ---")
    conf_req, conf_res_init = conf_mgr.request_confirmation(shutdown_plan, authenticated_user=owner_user)
    print(f"Confirmation Request Created ID: {conf_req.confirmation_id}, State: {conf_req.state}")
    rej_res = conf_mgr.process_user_response("no cancel stop", owner_user.user_id, shutdown_plan, conf_req.confirmation_id)
    print(f"User Response Processed: State={rej_res.state}, Reason='{rej_res.reason}'")
    exec_rejected = task_executor.execute_plan(shutdown_plan, authenticated_user=owner_user, confirmation_id=conf_req.confirmation_id)
    print(f"Outcome State: {exec_rejected.state}, Success={exec_rejected.success}, Message='{exec_rejected.message}'")

    # Scenario 8: Shutdown Request With Valid User Approval (Dry-Run Mode)
    print("\n--- Scenario 8: Shutdown Request With Valid Approval (Dry-Run Mode) ---")
    conf_req2, conf_res_init2 = conf_mgr.request_confirmation(shutdown_plan, authenticated_user=owner_user)
    print(f"Confirmation Request Created ID: {conf_req2.confirmation_id}, State: {conf_req2.state}")
    app_res = conf_mgr.process_user_response("yes approve shutdown", owner_user.user_id, shutdown_plan, conf_req2.confirmation_id)
    print(f"User Response Processed: State={app_res.state}, Reason='{app_res.reason}'")
    exec_approved = task_executor.execute_plan(shutdown_plan, authenticated_user=owner_user, confirmation_id=conf_req2.confirmation_id)
    print(f"Outcome State: {exec_approved.state}")
    print(f"Success: {exec_approved.success}")
    print(f"Message: {exec_approved.message}")
    if exec_approved.step_results:
        print(f"Step Result Message: {exec_approved.step_results[0].message}")

    # Scenario 9: Unauthorized User Attempt (Unauthenticated User)
    print("\n--- Scenario 9: Unauthorized User Attempt (Unauthenticated User = None) ---")
    plan_unauth = TaskPlan(plan_id="plan_unauth_demo", original_request="Shutdown", steps=[shutdown_step], overall_risk_level=RiskLevel.HIGH_RISK)
    exec_unauth = task_executor.execute_plan(plan_unauth, authenticated_user=None)
    print(f"Outcome State: {exec_unauth.state}, Success={exec_unauth.success}, Message='{exec_unauth.message}'")

    # Scenario 10: Guest Attempt (GUEST User Role)
    print("\n--- Scenario 10: Guest Attempt (GUEST User Role) ---")
    plan_guest = TaskPlan(plan_id="plan_guest_demo", original_request="Shutdown", steps=[shutdown_step], overall_risk_level=RiskLevel.HIGH_RISK)
    exec_guest = task_executor.execute_plan(plan_guest, authenticated_user=guest_user)
    print(f"Outcome State: {exec_guest.state}, Success={exec_guest.success}, Message='{exec_guest.message}'")

    # Scenario 11: Dry-Run System Operations Summary
    print("\n--- Scenario 11: Dry-Run Mode Verification ---")
    print(f"SystemController real_actions_enabled: {sys_controller.real_actions_enabled}")
    res_lock = sys_controller.lock_system()
    res_sleep = sys_controller.sleep_system()
    res_restart = sys_controller.restart_system()
    res_shut = sys_controller.shutdown_system()
    print(f"Lock (Dry-Run): executed={res_lock.executed}, message='{res_lock.message}'")
    print(f"Sleep (Dry-Run): executed={res_sleep.executed}, message='{res_sleep.message}'")
    print(f"Restart (Dry-Run): executed={res_restart.executed}, message='{res_restart.message}'")
    print(f"Shutdown (Dry-Run): executed={res_shut.executed}, message='{res_shut.message}'")

    print("\n" + "=" * 80)
    print("PART 23 DEMONSTRATION COMPLETED SUCCESSFULLY (ZERO OS MUTATIONS EXECUTED)")
    print("=" * 80)


if __name__ == "__main__":
    main()
