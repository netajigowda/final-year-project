"""
Demo Script for Part 24 — Security Audit Logging & Event Monitoring.
Demonstrates deterministic, software-only structured audit event recording, metadata sanitization,
hash chain integrity checking, read-only event querying, and integration across Authentication,
Authorization, PlanSafetyGate, ConfirmationManager, TaskExecutor, and ActionExecutor.

STRICT SAFETY GUARANTEE:
THIS DEMO RUNS IN SAFE SOFTWARE-ONLY SIMULATION MODE.
NO REAL SHUTDOWN/RESTART/SLEEP/LOCK ACTIONS WILL BE EXECUTED ON THE HOST OS.
"""

import logging
import tempfile
from pathlib import Path

from action.action_executor import ActionExecutor
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from audit.audit_event_type import AuditEventType
from audit.audit_logger import AuditLogger
from audit.audit_query import AuditQuery
from audit.audit_severity import AuditSeverity
from audit.audit_store import AuditStore
from confirmation.confirmation_manager import ConfirmationManager
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from system.system_controller import SystemController

# Configure logging format
logging.basicConfig(level=logging.INFO, format="%(asctime)s | [%(levelname)s] | %(message)s")
logger = logging.getLogger("Part24AuditDemo")


def main():
    print("=" * 80)
    print("      JARVIS PART 24 — SECURITY AUDIT LOGGING & EVENT MONITORING DEMO")
    print("=" * 80)
    print("MODE: SAFE SOFTWARE-ONLY SIMULATION")
    print("All security audit events are stored in a temporary JSON Lines store with SHA-256 hash chaining.")
    print("Zero OS actions executed on host computer.")
    print("=" * 80)

    # Temporary audit store for demo
    tmp_dir = tempfile.TemporaryDirectory()
    audit_file = Path(tmp_dir.name) / "demo_audit.jsonl"

    store = AuditStore(log_file_path=audit_file)
    audit_logger = AuditLogger(store=store)
    audit_query = AuditQuery(store=store)

    authz_manager = AuthorizationManager(audit_logger=audit_logger)
    safety_gate = PlanSafetyGate(audit_logger=audit_logger)
    conf_manager = ConfirmationManager(safety_gate=safety_gate, audit_logger=audit_logger)
    sys_controller = SystemController(config={"enabled": True, "real_actions_enabled": False})
    action_executor = ActionExecutor(system_controller=sys_controller, config={"enabled": True}, audit_logger=audit_logger)
    task_executor = TaskExecutor(
        action_executor=action_executor,
        plan_safety_gate=safety_gate,
        authorization_manager=authz_manager,
        confirmation_manager=conf_manager,
        audit_logger=audit_logger,
    )

    owner_user = User(user_id="owner_boss", display_name="Primary Owner", role=UserRole.OWNER)
    guest_user = User(user_id="guest_visitor", display_name="Guest Visitor", role=UserRole.GUEST)

    print("\n--- DEMO 1: Successful Authentication ---")
    res1 = audit_logger.log_authentication(success=True, user_id=owner_user.user_id, role="OWNER", message="Owner authenticated via biometric verification.")
    print(f"Logged Event ID: {res1.event_id}, SHA-256 Hash: {res1.hash[:16]}...")

    print("\n--- DEMO 2: Unknown User Attempt ---")
    res2 = audit_logger.log_authentication(success=False, user_id="stranger_99", role="UNKNOWN", message="Unknown user attempted access.")
    print(f"Logged Event ID: {res2.event_id}, Severity: {res2.severity}, Hash: {res2.hash[:16]}...")

    print("\n--- DEMO 3: Authorized User Performs Safe Operation ---")
    is_auth3, reason3 = authz_manager.is_authorized(owner_user, AssistantIntent.GET_CPU_USAGE)
    print(f"Authorization Decision: allowed={is_auth3}, reason='{reason3}'")

    print("\n--- DEMO 4: Unauthorized User Attempts Privileged Operation ---")
    is_auth4, reason4 = authz_manager.is_authorized(guest_user, AssistantIntent.SYSTEM_SHUTDOWN)
    print(f"Authorization Decision: allowed={is_auth4}, reason='{reason4}'")

    print("\n--- DEMO 5: High-Risk Operation Requires Confirmation ---")
    step_shut = TaskStep(step_id="s_shut", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
    plan_shut = TaskPlan(plan_id="plan_audit_demo", original_request="Shutdown computer", steps=[step_shut], overall_risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
    val_res = safety_gate.validate(plan_shut)
    print(f"Safety Gate Outcome: is_safe={val_res.is_safe}, requires_confirmation={val_res.requires_confirmation}")

    print("\n--- DEMO 6: User Approves Confirmation ---")
    conf_req, _ = conf_manager.request_confirmation(plan_shut, authenticated_user=owner_user)
    app_res = conf_manager.process_user_response("yes approve shutdown", owner_user.user_id, plan_shut, conf_req.confirmation_id)
    print(f"Confirmation Approval: state={app_res.state}, reason='{app_res.reason}'")

    print("\n--- DEMO 7: User Rejects Confirmation ---")
    plan_shut2 = TaskPlan(plan_id="plan_audit_rej", original_request="Shutdown", steps=[step_shut], overall_risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
    conf_req2, _ = conf_manager.request_confirmation(plan_shut2, authenticated_user=owner_user)
    rej_res = conf_manager.process_user_response("no cancel stop", owner_user.user_id, plan_shut2, conf_req2.confirmation_id)
    print(f"Confirmation Rejection: state={rej_res.state}, reason='{rej_res.reason}'")

    print("\n--- DEMO 8: Task Execution Failure ---")
    res8 = audit_logger.log_execution(status="FAILED", plan_id="plan_broken", message="Step 2 failed due to missing file target.")
    print(f"Task Execution Failure Logged: event_id={res8.event_id}, status=FAILED")

    print("\n--- DEMO 9: Emergency Stop ---")
    res9 = audit_logger.log_execution(status="EMERGENCY_STOP", plan_id="plan_active", message="Emergency stop triggered by user voice command!")
    print(f"Emergency Stop Logged: event_id={res9.event_id}, severity={res9.severity}")

    print("\n--- DEMO 10: Audit Event Query ---")
    q_all = audit_query.query_events()
    print(f"Total Logged Audit Events: {q_all.total_events}")
    q_sec = audit_query.query_recent_security_events()
    print(f"Retrieved Security Events (HIGH/CRITICAL/Failures): {q_sec.returned_events}")
    for idx, evt in enumerate(q_sec.events[:3], start=1):
        print(f"  [{idx}] {evt.timestamp:.2f} | [{evt.severity}] {evt.event_type} | user={evt.user_id} | msg='{evt.message}'")

    print("\n--- DEMO 11: Audit Integrity Verification (SHA-256 Hash Chain) ---")
    integ_res = audit_query.verify_integrity()
    print(f"Chain Integrity Status: is_valid={integ_res.is_valid}, total_events={integ_res.total_events}")
    print(f"Integrity Message: '{integ_res.message}'")

    print("\n--- DEMO 12: Sensitive-Data Sanitization ---")
    sensitive_input = {
        "user_id": "owner_boss",
        "password": "SuperSecretPassword99!",
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "raw_embedding": [0.12, 0.34, 0.56, 0.78] * 20,
        "query": "SEARCH weather in Hyderabad",
    }
    clean_meta = audit_logger.sanitize_metadata(sensitive_input)
    print("Raw Input Keys:", list(sensitive_input.keys()))
    print("Sanitized Output Metadata:")
    for k, v in clean_meta.items():
        print(f"  {k}: {v}")

    print("\n" + "=" * 80)
    print("PART 24 AUDIT LOGGING DEMONSTRATION COMPLETED SUCCESSFULLY")
    print("=" * 80)

    tmp_dir.cleanup()


if __name__ == "__main__":
    main()
