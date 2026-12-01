"""
Demo script for Part 17 — Multi-User Authentication & Authorization.
Demonstrates owner setup, multi-user registration, identity verification, role-based authorization,
and integration with PlanSafetyGate.
IMPORTANT: THIS DEMO DOES NOT EXECUTE ANY OS ACTIONS OR OS APIS.
"""

from assistant.assistant_intent import AssistantIntent
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user_role import UserRole
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate


def run_demo():
    print("==================================================")
    print("JARVIS MULTI-USER AUTHENTICATION & AUTHORIZATION DEMO (PART 17)")
    print("==================================================\n")

    auth_mgr = AuthenticationManager(min_confidence=0.70)
    authz_mgr = AuthorizationManager()
    gate = PlanSafetyGate()

    # 1. Register Owner
    print("--- 1. Initial Setup: Owner Registration ---")
    ok, msg = auth_mgr.register_owner("user_001", "Project Owner", {"token": "owner_passcode_123"})
    print(f"Owner Registration Status: {ok} | Message: {msg}")

    # Authenticate Owner
    auth_res = auth_mgr.authenticate({"user_id": "user_001", "token": "owner_passcode_123", "simulated_confidence": 0.95})
    print(f"Owner Authentication:      {auth_res.success} | Role: {auth_res.role} | State: {auth_res.state}\n")

    # 2. Owner registers Authorized User (Guide)
    print("--- 2. Multi-User Registration: Owner Adds Authorized User ---")
    ok, msg = auth_mgr.register_user("user_002", "Guide User", UserRole.AUTHORIZED_USER, {"token": "guide_passcode_456"})
    print(f"Guide Registration Status: {ok} | Message: {msg}\n")

    # 3. Non-owner attempt to register another user
    print("--- 3. Permission Enforcement: Non-Owner Tries to Register User ---")
    # Authenticate Guide
    auth_mgr.authenticate({"user_id": "user_002", "token": "guide_passcode_456", "simulated_confidence": 0.92})
    ok, msg = auth_mgr.register_user("user_003", "Hacker User", UserRole.AUTHORIZED_USER, {"token": "hack_passcode"})
    print(f"Registration Attempt:      {ok} | Reason: {msg}\n")

    # 4. Unknown / Low-confidence authentication attempt
    print("--- 4. Fail-Closed Security: Low-Confidence / Unknown Identity ---")
    res_low = auth_mgr.authenticate({"user_id": "user_002", "token": "guide_passcode_456", "simulated_confidence": 0.40})
    print(f"Low Confidence (0.40):    Success={res_low.success} | State={res_low.state} | Reason={res_low.reason}")

    res_unk = auth_mgr.authenticate({"user_id": "unknown_stranger", "token": "wrong"})
    print(f"Unknown Stranger:         Success={res_unk.success} | State={res_unk.state} | Reason={res_unk.reason}\n")

    # 5. Role-Based Authorization Evaluation
    print("--- 5. Authorization Evaluation Across Roles ---")
    # Re-authenticate Owner
    auth_mgr.authenticate({"user_id": "user_001", "token": "owner_passcode_123", "simulated_confidence": 0.95})
    owner = auth_mgr.get_current_user()

    # Re-get Guide
    guide = auth_mgr.get_user("user_002")

    # Intent checks
    print(f"Owner for OPEN_APPLICATION:  {authz_mgr.is_authorized(owner, AssistantIntent.OPEN_APPLICATION)[0]}")
    print(f"Guide for OPEN_APPLICATION:  {authz_mgr.is_authorized(guide, AssistantIntent.OPEN_APPLICATION)[0]}")
    print(f"Guide for REGISTER_USER:     {authz_mgr.is_authorized(guide, 'REGISTER_USER')[0]}")
    print(f"Unknown for SEARCH:          {authz_mgr.is_authorized(None, AssistantIntent.SEARCH)[0]}\n")

    # 6. Integration: Auth + Authz + Plan Safety Gate
    print("--- 6. Architectural Pipeline Integration (Auth + Authz + Safety Gate) ---")
    plan = TaskPlan(plan_id="p101", original_request="shutdown computer", status="READY")
    plan.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, risk_level="HIGH_RISK"))

    print(f"Plan Request:                '{plan.original_request}'")
    is_authz, authz_reason = authz_mgr.is_authorized(owner, AssistantIntent.SYSTEM_SHUTDOWN, plan)
    print(f"Owner Authorized?:           {is_authz} ({authz_reason})")

    safety_res = gate.validate(plan)
    print(f"Safety Gate Status:          {safety_res.status}")
    print(f"Requires Confirmation?:      {safety_res.requires_confirmation}")
    print(f"Can Execute?:                {safety_res.can_execute}\n")

    print("==================================================")
    print("DEMO COMPLETED — NO OS ACTIONS EXECUTED")
    print("==================================================")


if __name__ == "__main__":
    run_demo()
