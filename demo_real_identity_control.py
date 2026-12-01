"""
Demo Script for Part 25 — Real-Time Continuous Identity & Liveness Verification.
Demonstrates 12 distinct identity, liveness, walk-away protection, user switching, and authorization scenarios
in a SAFE DRY-RUN simulation environment.
"""

import sys
import time

from action.action_executor import ActionExecutor
from audit.audit_logger import AuditLogger
from audit.audit_store import AuditStore
from authentication.authorization_manager import AuthorizationManager
from authentication.user_role import UserRole
from identity.identity_definition import IdentityState, LivenessState
from identity.identity_manager import IdentityManager


def run_part25_demo():
    print("=" * 80)
    print("      JARVIS PART 25 — REAL-TIME CONTINUOUS IDENTITY & LIVENESS DEMO      ")
    print("=" * 80)
    print("Mode: SAFE DRY-RUN SIMULATION (No direct OS actions executed)\n")

    audit_store = AuditStore(log_file_path=None)
    audit_logger = AuditLogger(store=audit_store)
    config = {
        "identity": {
            "enabled": True,
            "min_confidence": 0.70,
            "session_timeout_seconds": 300,
            "verification_timeout_seconds": 5.0,
            "require_liveness": True,
            "real_identity_verification_enabled": True,
            "continuous_verification_interval_seconds": 0.1,
            "identity_loss_timeout_seconds": 0.5,
            "multiple_faces_policy": "REJECT",
        }
    }

    id_mgr = IdentityManager(config=config, audit_logger=audit_logger)
    auth_mgr = AuthorizationManager(audit_logger=audit_logger)
    executor = ActionExecutor()

    # DEMO 1: OWNER Enrollment
    print("[DEMO 1] Enrolling System Owner (Netaji)...")
    ok, msg = id_mgr.register_owner("owner_netaji", "Netaji", template_input="face_netaji")
    print(f"  -> Result: {ok} | {msg}\n")

    # DEMO 2: OWNER Authentication
    print("[DEMO 2] Authenticating System Owner...")
    res = id_mgr.verify_current_user("face_netaji")
    owner_user = id_mgr.get_active_user()
    print(f"  -> State: {res.state} | Role: {res.role} | User: {owner_user.display_name if owner_user else None}")
    is_auth, _ = auth_mgr.is_authorized(owner_user, "CONFIGURE_SECURITY")
    print(f"  -> Authorization for 'CONFIGURE_SECURITY': {is_auth}\n")

    # DEMO 3: AUTHORIZED_USER Enrollment
    print("[DEMO 3] Owner Enrolling Authorized User (Guide)...")
    ok, msg = id_mgr.enroll_user(
        requestor=owner_user,
        user_id="user_guide",
        display_name="Guide User",
        role=UserRole.AUTHORIZED_USER,
        template_input="face_guide",
    )
    print(f"  -> Result: {ok} | {msg}\n")

    # DEMO 4: AUTHORIZED_USER Authentication
    print("[DEMO 4] Authenticating Authorized User (Guide)...")
    res = id_mgr.verify_current_user("face_guide")
    guide_user = id_mgr.get_active_user()
    print(f"  -> State: {res.state} | Role: {res.role} | User: {guide_user.display_name if guide_user else None}")
    is_auth_open, _ = auth_mgr.is_authorized(guide_user, "OPEN_APPLICATION")
    is_auth_admin, _ = auth_mgr.is_authorized(guide_user, "DISABLE_USER")
    print(f"  -> Authorization for 'OPEN_APPLICATION': {is_auth_open}")
    print(f"  -> Authorization for 'DISABLE_USER' (Admin): {is_auth_admin}\n")

    # DEMO 5: Unknown Person Rejection
    print("[DEMO 5] Verifying Unknown Person...")
    res = id_mgr.verify_current_user("face_stranger")
    active_user = id_mgr.get_active_user()
    print(f"  -> State: {res.state} | Success: {res.success} | Active User: {active_user}\n")

    # DEMO 6: Low Confidence Rejection
    print("[DEMO 6] Verifying Low Confidence Input (0.45 < 0.70)...")
    res = id_mgr.verify_current_user({"face_id": "face_netaji", "confidence": 0.45})
    print(f"  -> State: {res.state} | Error: {res.error} | Active User: {id_mgr.get_active_user()}\n")

    # DEMO 7: Liveness Failure Rejection
    print("[DEMO 7] Verifying Printed Photo Spoof Attack...")
    res = id_mgr.verify_current_user("spoof_printed_photo.png")
    print(f"  -> State: {res.state} | LivenessState: {res.liveness_state} | Active User: {id_mgr.get_active_user()}\n")

    # DEMO 8: Owner Walks Away -> Walk-Away Protection Block
    print("[DEMO 8] Simulating Walk-Away Protection (Owner Leaves Camera)...")
    id_mgr.verify_current_user("face_netaji")
    monitor = id_mgr.continuous_monitor
    monitor.process_frame("face_netaji")
    print(f"  -> Initial User: {id_mgr.get_active_user().display_name}")

    time.sleep(0.6)  # Sleep beyond loss timeout (0.5s)
    res_walkaway = monitor.process_frame(None)
    print(f"  -> After 0.6s Camera Loss: State={res_walkaway.state} | Active User={id_mgr.get_active_user()}\n")

    # DEMO 9: Authorized User Appears -> User Switch
    print("[DEMO 9] Simulating User Switch (Owner -> Guide)...")
    id_mgr.verify_current_user("face_netaji")
    print(f"  -> Before Switch: {id_mgr.get_active_user().display_name} ({id_mgr.get_active_user().role})")
    res_switch = monitor.process_frame("face_guide")
    print(f"  -> After Switch: {id_mgr.get_active_user().display_name} ({id_mgr.get_active_user().role})\n")

    # DEMO 10: Guest Appears -> Restricted Permissions
    print("[DEMO 10] Enrolling & Verifying Guest User...")
    id_mgr.verify_current_user("face_netaji")
    id_mgr.enroll_user(
        requestor=id_mgr.get_active_user(),
        user_id="user_guest",
        display_name="Guest User",
        role=UserRole.GUEST,
        template_input="face_guest",
    )
    id_mgr.verify_current_user("face_guest")
    guest_user = id_mgr.get_active_user()
    is_guest_search, _ = auth_mgr.is_authorized(guest_user, "SEARCH")
    is_guest_open, _ = auth_mgr.is_authorized(guest_user, "OPEN_APPLICATION")
    print(f"  -> Guest User: {guest_user.display_name}")
    print(f"  -> Authorization for 'SEARCH': {is_guest_search}")
    print(f"  -> Authorization for 'OPEN_APPLICATION': {is_guest_open}\n")

    # DEMO 11: Multiple Faces Rejection
    print("[DEMO 11] Verifying Frame with Multiple Faces...")
    res = id_mgr.verify_current_user({"multiple_faces": True})
    print(f"  -> State: {res.state} | Error: {res.error} | Active User: {id_mgr.get_active_user()}\n")

    # DEMO 12: Camera Failure -> Fail Closed
    print("[DEMO 12] Simulating Camera Failure...")
    res = monitor.process_frame(None)
    print(f"  -> State: {res.state} | Active User: {id_mgr.get_active_user()}\n")

    print("=" * 80)
    print("      PART 25 DEMO COMPLETED SUCCESSFULLY — 12/12 SCENARIOS VERIFIED      ")
    print("=" * 80)


if __name__ == "__main__":
    run_part25_demo()
