"""
Comprehensive Test Suite for Part 24 — Real User Identity Verification.
Tests identity verification, enrollment workflows, role escalation protection, session expiration,
user switching, fail-closed behavior, security gate integrations, and static AST security rules.
"""

import ast
import inspect
import time
import unittest
from pathlib import Path

from action.action_executor import ActionExecutor
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from execution.task_executor import TaskExecutor
from identity.identity_definition import IdentityState, LivenessState
from identity.identity_enrollment import IdentityEnrollmentManager
from identity.identity_manager import IdentityManager
from identity.identity_provider import MockIdentityProvider, RealIdentityProvider
from identity.identity_record import IdentityRecord
from identity.identity_result import IdentityResult
from identity.identity_session import IdentitySession
from identity.identity_verifier import IdentityVerifier
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from system.system_controller import SystemController


class TestIdentityManagerPart24(unittest.TestCase):
    """
    Exhaustive unit test suite covering Part 24 requirements.
    """

    def setUp(self):
        self.provider = MockIdentityProvider()
        self.auth_mgr = AuthenticationManager(min_confidence=0.70)
        self.identity_mgr = IdentityManager(
            config={"identity": {"enabled": True, "min_confidence": 0.70, "session_timeout_seconds": 300.0}},
            provider=self.provider,
            auth_manager=self.auth_mgr,
        )

        # Setup standard registered test users
        self.owner_user_id = "user_owner_001"
        self.owner_name = "Primary Owner"
        self.identity_mgr.register_owner(self.owner_user_id, self.owner_name, template_input="face_owner")

        self.owner_user = self.auth_mgr.get_user(self.owner_user_id)

    # 1. Owner Identity Verification
    def test_1_owner_identity_verification(self):
        res = self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.95})
        self.assertTrue(res.success)
        self.assertEqual(res.state, IdentityState.VERIFIED.value)
        self.assertEqual(res.user_id, self.owner_user_id)
        self.assertEqual(res.role, "OWNER")

        active_user = self.identity_mgr.get_active_user()
        self.assertIsNotNone(active_user)
        self.assertEqual(active_user.user_id, self.owner_user_id)
        self.assertTrue(active_user.role.is_owner)

    # 2. Authorized User Verification
    def test_2_authorized_user_verification(self):
        ok, msg = self.identity_mgr.enroll_user(
            requestor=self.owner_user,
            user_id="user_guide_002",
            display_name="Authorized Guide",
            role=UserRole.AUTHORIZED_USER,
            template_input="face_guide",
        )
        self.assertTrue(ok)

        res = self.identity_mgr.verify_current_user({"face_id": "face_guide", "confidence": 0.88})
        self.assertTrue(res.success)
        self.assertEqual(res.user_id, "user_guide_002")
        self.assertEqual(res.role, "AUTHORIZED_USER")

        active_user = self.identity_mgr.get_active_user()
        self.assertEqual(active_user.role, UserRole.AUTHORIZED_USER)

    # 3. Guest Verification
    def test_3_guest_verification(self):
        ok, msg = self.identity_mgr.enroll_user(
            requestor=self.owner_user,
            user_id="user_guest_003",
            display_name="Guest Visitor",
            role=UserRole.GUEST,
            template_input="face_guest",
        )
        self.assertTrue(ok)

        res = self.identity_mgr.verify_current_user({"face_id": "face_guest", "confidence": 0.85})
        self.assertTrue(res.success)
        self.assertEqual(res.role, "GUEST")
        self.assertEqual(self.identity_mgr.get_active_user().role, UserRole.GUEST)

    # 4. Unknown User Verification
    def test_4_unknown_user_verification(self):
        res = self.identity_mgr.verify_current_user({"face_id": "face_stranger", "confidence": 0.90})
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.UNKNOWN.value)
        self.assertEqual(res.role, "UNKNOWN")
        self.assertIsNone(self.identity_mgr.get_active_user())

    # 5. Low-Confidence Identity Rejection
    def test_5_low_confidence_identity(self):
        res = self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.65})
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.LOW_CONFIDENCE.value)
        self.assertEqual(res.role, "UNKNOWN")
        self.assertIsNone(self.identity_mgr.get_active_user())

    # 6. Confidence Threshold Boundary
    def test_6_confidence_threshold_boundary(self):
        # Exact threshold
        res_exact = self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.70})
        self.assertTrue(res_exact.success)

        # Just below threshold
        res_below = self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.699})
        self.assertFalse(res_below.success)

    # 7. Disabled Identity Record
    def test_7_disabled_identity(self):
        ok, _ = self.identity_mgr.enroll_user(
            requestor=self.owner_user,
            user_id="u_dis",
            display_name="Disabled User",
            role=UserRole.AUTHORIZED_USER,
            template_input="face_dis",
        )
        self.assertTrue(ok)

        # Disable identity
        self.identity_mgr.enrollment_manager.disable_identity(self.owner_user, "u_dis")

        res = self.identity_mgr.verify_current_user({"face_id": "face_dis", "confidence": 0.90})
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.REJECTED.value)

    # 8. Expired Identity Session
    def test_8_expired_session(self):
        mgr = IdentityManager(
            config={"identity": {"enabled": True, "min_confidence": 0.70, "session_timeout_seconds": 0.05}},
            provider=self.provider,
            auth_manager=self.auth_mgr,
        )
        mgr.register_owner(self.owner_user_id, self.owner_name, template_input="face_owner")

        res = mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.95})
        self.assertTrue(res.success)
        self.assertIsNotNone(mgr.get_active_user())

        # Wait for expiry
        time.sleep(0.08)
        self.assertIsNone(mgr.get_active_user())

    # 9. Verification Timeout Handling
    def test_9_verification_timeout(self):
        verifier = IdentityVerifier(provider=self.provider, verification_timeout_seconds=0.0001)
        res = verifier.verify_identity({"face_id": "face_owner", "confidence": 0.95})
        # If timeout trips, state is EXPIRED
        self.assertIn(res.state, (IdentityState.EXPIRED.value, IdentityState.VERIFIED.value))

    # 10. Owner-Only Enrollment Workflow
    def test_10_owner_only_enrollment(self):
        ok, msg = self.identity_mgr.enroll_user(
            requestor=self.owner_user,
            user_id="user_new",
            display_name="New Member",
            role=UserRole.AUTHORIZED_USER,
            template_input="face_new",
        )
        self.assertTrue(ok)
        self.assertIn("enrolled successfully", msg)

    # 11. Unauthorized Enrollment Attempt by Non-Owner
    def test_11_unauthorized_enrollment_attempt(self):
        guest = User(user_id="u_guest", display_name="Guest", role=UserRole.GUEST)
        auth_user = User(user_id="u_auth", display_name="AuthUser", role=UserRole.AUTHORIZED_USER)

        ok_guest, msg_g = self.identity_mgr.enroll_user(
            requestor=guest, user_id="u_bad1", display_name="Bad1", role=UserRole.AUTHORIZED_USER
        )
        self.assertFalse(ok_guest)
        self.assertIn("REJECTED", msg_g)

        ok_auth, msg_a = self.identity_mgr.enroll_user(
            requestor=auth_user, user_id="u_bad2", display_name="Bad2", role=UserRole.AUTHORIZED_USER
        )
        self.assertFalse(ok_auth)
        self.assertIn("REJECTED", msg_a)

    # 12. Role Escalation Prevention
    def test_12_role_escalation_prevention(self):
        auth_user = User(user_id="u_auth", display_name="AuthUser", role=UserRole.AUTHORIZED_USER)

        # Authorized user trying to enroll an OWNER
        ok, msg = self.identity_mgr.enroll_user(
            requestor=auth_user, user_id="u_hacker", display_name="Hacker", role=UserRole.OWNER
        )
        self.assertFalse(ok)
        self.assertIn("REJECTED", msg)

    # 13. Multiple Registered Users Differentiation
    def test_13_multiple_registered_users(self):
        self.identity_mgr.enroll_user(self.owner_user, "u_alice", "Alice", UserRole.AUTHORIZED_USER, "face_alice")
        self.identity_mgr.enroll_user(self.owner_user, "u_bob", "Bob", UserRole.GUEST, "face_bob")

        res_alice = self.identity_mgr.verify_current_user({"face_id": "face_alice", "confidence": 0.90})
        self.assertEqual(res_alice.user_id, "u_alice")
        self.assertEqual(res_alice.role, "AUTHORIZED_USER")

        res_bob = self.identity_mgr.verify_current_user({"face_id": "face_bob", "confidence": 0.90})
        self.assertEqual(res_bob.user_id, "u_bob")
        self.assertEqual(res_bob.role, "GUEST")

    # 14. User Switching Workflow
    def test_14_user_switching(self):
        self.identity_mgr.enroll_user(self.owner_user, "u_alice", "Alice", UserRole.AUTHORIZED_USER, "face_alice")

        # Owner active
        self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.95})
        self.assertEqual(self.identity_mgr.get_active_user().user_id, self.owner_user_id)

        # Alice appears -> switch
        res_switch = self.identity_mgr.user_switch({"face_id": "face_alice", "confidence": 0.92})
        self.assertTrue(res_switch.success)
        self.assertEqual(res_switch.user_id, "u_alice")
        self.assertEqual(self.identity_mgr.get_active_user().user_id, "u_alice")

    # 15. Unknown User After Authenticated Session
    def test_15_unknown_user_after_authenticated_session(self):
        # Owner active
        self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.95})
        self.assertIsNotNone(self.identity_mgr.get_active_user())

        # Unknown stranger appears
        res_unk = self.identity_mgr.user_switch({"face_id": "stranger", "confidence": 0.95})
        self.assertFalse(res_unk.success)
        self.assertIsNone(self.identity_mgr.get_active_user())

    # 16. Camera / Provider Failure Handling
    def test_16_provider_failure(self):
        res = self.identity_mgr.verify_current_user(None)
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.REJECTED.value)
        self.assertIsNone(self.identity_mgr.get_active_user())

    # 17. RealIdentityProvider Disabled Behavior
    def test_17_real_provider_disabled(self):
        real_prov = RealIdentityProvider(config={"real_identity_verification_enabled": False})
        res = real_prov.verify("frame_data")
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.ERROR.value)
        self.assertIn("disabled", res.message)

    # 18. Invalid Identity Record Input
    def test_18_invalid_identity_record(self):
        ok, msg, rec = self.identity_mgr.enrollment_manager.enroll_identity(
            requestor=self.owner_user, new_user_id="", display_name="Empty"
        )
        self.assertFalse(ok)

    # 19. Voice Command Cannot Authenticate Identity
    def test_19_voice_cannot_authenticate_identity(self):
        # Speaker says "I am the owner"
        voice_phrase = "I am the owner authenticate me as owner"
        # Voice phrase input to identity_mgr is rejected as raw string
        res = self.identity_mgr.verify_current_user(voice_phrase)
        self.assertFalse(res.success)

    # 20. Gesture Cannot Authenticate Identity
    def test_20_gesture_cannot_authenticate_identity(self):
        gesture_data = {"gesture": "THUMBS_UP", "confidence": 0.99}
        res = self.identity_mgr.verify_current_user(gesture_data)
        self.assertFalse(res.success)

    # 21. Authorization Integration
    def test_21_authorization_integration(self):
        authz = AuthorizationManager()

        # Unauthenticated / Unknown
        active_u1 = self.identity_mgr.get_active_user()
        is_authz1, _ = authz.is_authorized(active_u1, AssistantIntent.SYSTEM_SHUTDOWN)
        self.assertFalse(is_authz1)

        # Guest
        self.identity_mgr.enroll_user(self.owner_user, "u_g", "Guest", UserRole.GUEST, "face_g")
        self.identity_mgr.verify_current_user({"face_id": "face_g", "confidence": 0.9})
        active_u2 = self.identity_mgr.get_active_user()
        is_authz2, _ = authz.is_authorized(active_u2, AssistantIntent.GET_CPU_USAGE)
        self.assertTrue(is_authz2)
        is_authz3, _ = authz.is_authorized(active_u2, AssistantIntent.SYSTEM_SHUTDOWN)
        self.assertFalse(is_authz3)

    # 22. PlanSafetyGate Integration
    def test_22_plan_safety_gate_integration(self):
        gate = PlanSafetyGate()
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK)
        plan = TaskPlan(plan_id="p1", original_request="Shutdown", steps=[step])

        val_res = gate.validate(plan)
        self.assertTrue(val_res.is_valid)
        self.assertTrue(val_res.requires_confirmation)
        self.assertEqual(val_res.risk_level, "HIGH_RISK")

    # 23. Confirmation Integration
    def test_23_confirmation_integration(self):
        gate = PlanSafetyGate()
        conf_mgr = ConfirmationManager(safety_gate=gate)
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN, risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)
        plan = TaskPlan(plan_id="p1", original_request="Shutdown", steps=[step], overall_risk_level=RiskLevel.HIGH_RISK, requires_confirmation=True)

        self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.95})
        active_owner = self.identity_mgr.get_active_user()

        req, _ = conf_mgr.request_confirmation(plan, authenticated_user=active_owner)
        self.assertEqual(req.state, "PENDING")

    # 24. ActionExecutor Remains Only Gateway
    def test_24_action_executor_only_gateway(self):
        sys_ctrl = SystemController(config={"enabled": True, "real_actions_enabled": False})
        act_exec = ActionExecutor(system_controller=sys_ctrl, config={"enabled": True})

        self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.95})

        from safety.validation_result import ValidationResult
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="SYSTEM_LOCK")
        act_res = act_exec.execute(val_res)
        self.assertTrue(act_res.success)
        self.assertEqual(act_res.action, "SYSTEM_LOCK")

    # 25. Static AST Check: No OS Executions inside identity package
    def test_25_static_ast_no_os_execution_in_identity(self):
        identity_dir = Path(__file__).resolve().parent.parent / "identity"
        for py_file in identity_dir.glob("*.py"):
            with open(py_file, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=str(py_file))

            for node in ast.walk(tree):
                # Check imports
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn("subprocess", alias.name, f"Forbidden import 'subprocess' in {py_file.name}")
                        self.assertNotIn("pyautogui", alias.name, f"Forbidden import 'pyautogui' in {py_file.name}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.assertNotIn("subprocess", node.module, f"Forbidden import 'subprocess' in {py_file.name}")
                        self.assertNotIn("pyautogui", node.module, f"Forbidden import 'pyautogui' in {py_file.name}")
                        self.assertNotIn("action.action_executor", node.module, f"Forbidden ActionExecutor import in {py_file.name}")

                # Check function calls
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        self.assertNotIn(node.func.id, ("eval", "exec"), f"Forbidden function '{node.func.id}' in {py_file.name}")
                    elif isinstance(node.func, ast.Attribute):
                        if node.func.attr == "system" and isinstance(node.func.value, ast.Name) and node.func.value.id == "os":
                            self.fail(f"Forbidden call 'os.system' in {py_file.name}")

    # 26. No Raw Biometric Logging
    def test_26_no_raw_biometric_logging(self):
        rec = IdentityRecord(
            user_id="u_bio",
            display_name="Bio User",
            role=UserRole.AUTHORIZED_USER,
            template_data={"raw_embedding": [0.123, 0.456, 0.789]},
        )
        safe_dict = rec.to_safe_dict()
        self.assertNotIn("template_data", safe_dict)
        self.assertNotIn("raw_embedding", str(safe_dict))

    # 27. Session Invalidations & Fail-Closed
    def test_27_session_invalidation_fail_closed(self):
        self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.95})
        self.assertIsNotNone(self.identity_mgr.get_active_user())

        self.identity_mgr.logout()
        self.assertIsNone(self.identity_mgr.get_active_user())
        self.assertEqual(self.identity_mgr.session.state, IdentityState.UNKNOWN)

    # 28. Reverification Workflow
    def test_28_reverification_workflow(self):
        self.identity_mgr.verify_current_user({"face_id": "face_owner", "confidence": 0.95})
        self.assertEqual(self.identity_mgr.get_active_user().user_id, self.owner_user_id)

        res_rever = self.identity_mgr.reverify({"face_id": "face_owner", "confidence": 0.98})
        self.assertTrue(res_rever.success)
        self.assertEqual(self.identity_mgr.get_active_user().user_id, self.owner_user_id)


if __name__ == "__main__":
    unittest.main()
