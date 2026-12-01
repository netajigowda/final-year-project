"""
Demo Script for Part 24 — Real User Identity Verification.
Demonstrates deterministic, software-only user identity registration, verification, enrollment,
privilege escalation prevention, user switching, fail-closed security, and integration with
Part 17 AuthorizationManager, PlanSafetyGate, ConfirmationManager, and TaskExecutor.

STRICT SAFETY GUARANTEE:
THIS DEMO RUNS IN SAFE SOFTWARE-ONLY MODE.
NO REAL BIOMETRIC TEMPLATES ARE SENT TO EXTERNAL CLOUD SERVICES.
NO PHYSICAL CAMERA IS REQUIRED. NO OS SHUTDOWN/RESTART/SLEEP/LOCK ACTIONS WILL BE EXECUTED.
"""

import logging
import sys
import time

from action.action_executor import ActionExecutor
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from confirmation.confirmation_state import ConfirmationState
from execution.task_executor import TaskExecutor
from identity.identity_definition import IdentityState
from identity.identity_manager import IdentityManager
from identity.identity_provider import MockIdentityProvider
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from system.system_controller import SystemController

# Configure logging format
logging.basicConfig(level=logging.INFO, format="%(asctime)s | [%(levelname)s] | %(message)s")
logger = logging.getLogger("Part24Demo")


def main():
    print("=" * 80)
    print("      JARVIS PART 24 — REAL USER IDENTITY VERIFICATION DEMONSTRATION")
    print("=" * 80)
    print("MODE: SAFE SOFTWARE-ONLY DETERMINISTIC SIMULATION")
    print("All biometric identity matchings are simulated using MockIdentityProvider.")
    print("Zero OS actions executed on host computer.")
    print("=" * 80)

    # 1. Initialize Subsystems
    provider = MockIdentityProvider()
    auth_manager = AuthenticationManager(min_confidence=0.70)
    identity_manager = IdentityManager(
        config={"identity": {"enabled": True, "min_confidence": 0.70, "session_timeout_seconds": 300.0}},
        provider=provider,
        auth_manager=auth_manager,
    )
    authz_manager = AuthorizationManager()
    safety_gate = PlanSafetyGate()
    conf_manager = ConfirmationManager(safety_gate=safety_gate)
    sys_controller = SystemController(config={"enabled": True, "real_actions_enabled": False})
    action_executor = ActionExecutor(system_controller=sys_controller, config={"enabled": True})
    task_executor = TaskExecutor(
        action_executor=action_executor,
        plan_safety_gate=safety_gate,
        authorization_manager=authz_manager,
        confirmation_manager=conf_manager,
    )

    print("\n" + "=" * 80)
    print("[1] DEMONSTRATING IDENTITY REGISTRATION & VERIFICATION WORKFLOWS:")
    print("=" * 80)

    # Scenario 1: Initial Owner Identity Registration
    print("\n--- Scenario 1: Owner Identity Registration ---")
    ok_owner, msg_owner = identity_manager.register_owner("owner_001", "Primary Owner", template_input="face_owner")
    print(f"Owner Registration: success={ok_owner}, message='{msg_owner}'")

    # Scenario 2: Owner Identity Verification
    print("\n--- Scenario 2: Owner Identity Verification ---")
    res_owner = identity_manager.verify_current_user({"face_id": "face_owner", "confidence": 0.95})
    print(f"Verification Result: success={res_owner.success}, state='{res_owner.state}', user_id='{res_owner.user_id}', role='{res_owner.role}'")
    active_user = identity_manager.get_active_user()
    print(f"Active Session User: '{active_user.display_name}' ({active_user.user_id}) | Role={active_user.role}")

    # Scenario 3: Authorized-User Enrollment by Owner
    print("\n--- Scenario 3: Authorized-User Enrollment by Owner ---")
    ok_guide, msg_guide = identity_manager.enroll_user(
        requestor=active_user,
        user_id="guide_002",
        display_name="Authorized Guide",
        role=UserRole.AUTHORIZED_USER,
        template_input="face_guide",
    )
    print(f"Enrollment Result: success={ok_guide}, message='{msg_guide}'")

    # Scenario 4: Guest Enrollment by Owner
    print("\n--- Scenario 4: Guest Enrollment by Owner ---")
    ok_guest, msg_guest = identity_manager.enroll_user(
        requestor=active_user,
        user_id="guest_003",
        display_name="Guest Visitor",
        role=UserRole.GUEST,
        template_input="face_guest",
    )
    print(f"Enrollment Result: success={ok_guest}, message='{msg_guest}'")

    # Scenario 5: User Switching (Switch from Owner to Authorized Guide)
    print("\n--- Scenario 5: User Switching (Owner -> Authorized Guide) ---")
    res_switch = identity_manager.user_switch({"face_id": "face_guide", "confidence": 0.92})
    print(f"Switch Verification: success={res_switch.success}, user_id='{res_switch.user_id}', role='{res_switch.role}'")
    print(f"Active Session User after switch: '{identity_manager.get_active_user().display_name}' ({identity_manager.get_active_user().role})")

    # Scenario 6: Guest Identity Verification
    print("\n--- Scenario 6: Guest Identity Verification ---")
    res_g_ver = identity_manager.user_switch({"face_id": "face_guest", "confidence": 0.88})
    print(f"Guest Verification: success={res_g_ver.success}, user_id='{res_g_ver.user_id}', role='{res_g_ver.role}'")

    # Scenario 7: Unknown Identity Detection (Fail-Closed)
    print("\n--- Scenario 7: Unknown Person Detected (Fail-Closed) ---")
    res_unk = identity_manager.user_switch({"face_id": "face_stranger", "confidence": 0.90})
    print(f"Unknown Result: success={res_unk.success}, state='{res_unk.state}', role='{res_unk.role}'")
    print(f"Active Session User: {identity_manager.get_active_user()}")

    # Scenario 8: Low-Confidence Identity Rejection
    print("\n--- Scenario 8: Low-Confidence Match Rejection ---")
    res_low = identity_manager.verify_current_user({"face_id": "face_owner", "confidence": 0.55})
    print(f"Low-Confidence Result: success={res_low.success}, state='{res_low.state}', message='{res_low.message}'")
    print(f"Active Session User: {identity_manager.get_active_user()}")

    print("\n" + "=" * 80)
    print("[2] DEMONSTRATING PRIVILEGE ESCALATION PREVENTION & SECURITY BOUNDARIES:")
    print("=" * 80)

    # Scenario 9: Unauthorized Enrollment Attempt by Guest
    print("\n--- Scenario 9: Unauthorized Enrollment Attempt by Guest ---")
    identity_manager.verify_current_user({"face_id": "face_guest", "confidence": 0.90})
    current_guest = identity_manager.get_active_user()
    ok_unauth, msg_unauth = identity_manager.enroll_user(
        requestor=current_guest,
        user_id="hacker_004",
        display_name="Unauthorized Admin",
        role=UserRole.AUTHORIZED_USER,
    )
    print(f"Guest Enrollment Attempt: success={ok_unauth}, message='{msg_unauth}'")

    # Scenario 10: Role Escalation Attempt via Voice Phrase Simulation
    print("\n--- Scenario 10: Role Escalation Prevention (Voice/Text cannot escalate role) ---")
    voice_attempt_input = "Make me the owner"
    res_voice = identity_manager.verify_current_user(voice_attempt_input)
    print(f"Voice Auth Attempt: success={res_voice.success}, state='{res_voice.state}', role='{res_voice.role}'")

    print("\n" + "=" * 80)
    print("[3] INTEGRATION WITH AUTHORIZATION, SAFETY GATE, & TASK EXECUTOR:")
    print("=" * 80)

    # Re-authenticate Owner for High-Risk Execution Demo
    identity_manager.verify_current_user({"face_id": "face_owner", "confidence": 0.96})
    active_owner = identity_manager.get_active_user()

    # Scenario 11: Owner Requests High-Risk System Shutdown
    print("\n--- Scenario 11: Owner High-Risk Shutdown (Authorization + Confirmation Required) ---")
    shutdown_step = TaskStep(step_id="step_shut", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
    shutdown_plan = TaskPlan(plan_id="plan_p24_demo", original_request="Shutdown computer", steps=[shutdown_step], overall_risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)

    # Check Authorization
    is_authz, authz_msg = authz_manager.is_authorized(active_owner, AssistantIntent.SYSTEM_SHUTDOWN, shutdown_plan)
    print(f"Authorization Gate: authorized={is_authz}, reason='{authz_msg}'")

    # Request Confirmation
    conf_req, _ = conf_manager.request_confirmation(shutdown_plan, authenticated_user=active_owner)
    print(f"Confirmation Request Created: ID='{conf_req.confirmation_id}', State='{conf_req.state}'")

    # Approve Confirmation
    conf_manager.process_user_response("yes confirm shutdown", active_owner.user_id, shutdown_plan, conf_req.confirmation_id)
    exec_res = task_executor.execute_plan(shutdown_plan, authenticated_user=active_owner, confirmation_id=conf_req.confirmation_id)
    print(f"TaskExecutor Execution Result: state='{exec_res.state}', success={exec_res.success}")
    if exec_res.step_results:
        print(f"Execution Output: '{exec_res.step_results[0].message}'")

    # Scenario 12: Unknown User Computer-Control Blocked
    print("\n--- Scenario 12: Computer-Control Request by Unknown User ---")
    identity_manager.logout()  # Session becomes UNKNOWN
    unknown_active = identity_manager.get_active_user()
    is_unk_authz, unk_msg = authz_manager.is_authorized(unknown_active, AssistantIntent.OPEN_APPLICATION)
    print(f"Authorization Gate for Unknown User: authorized={is_unk_authz}, reason='{unk_msg}'")

    print("\n" + "=" * 80)
    print("PART 24 DEMONSTRATION COMPLETED SUCCESSFULLY (ZERO OS MUTATIONS EXECUTED)")
    print("=" * 80)


if __name__ == "__main__":
    main()
