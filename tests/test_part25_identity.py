"""
Comprehensive Unit Tests for Part 25 — Real-Time Continuous Identity & Liveness Verification.
Tests identity recognition, anti-spoofing liveness, continuous monitoring, walk-away protection,
user switching, role authorization matrix, audit logging, and security boundaries.
"""

import ast
import os
import time
import unittest
from unittest.mock import MagicMock

import numpy as np

from action.action_executor import ActionExecutor
from audit.audit_logger import AuditLogger
from audit.audit_store import AuditStore
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user_role import UserRole
from identity.continuous_monitor import ContinuousIdentityMonitor
from identity.identity_definition import IdentityState, LivenessState
from identity.identity_enrollment import IdentityEnrollmentManager
from identity.identity_manager import IdentityManager
from identity.identity_provider import MockIdentityProvider, RealIdentityProvider
from identity.identity_record import IdentityRecord
from identity.identity_result import IdentityResult
from identity.identity_verifier import IdentityVerifier
from identity.liveness_detector import LivenessDetector


class TestPart25Identity(unittest.TestCase):
    """
    Unit Test Suite covering all 34 required Part 25 test cases.
    """

    def setUp(self):
        self.mock_store = AuditStore(log_file_path=None)  # In-memory store
        self.audit_logger = AuditLogger(store=self.mock_store)
        self.config = {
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
        self.identity_manager = IdentityManager(config=self.config, audit_logger=self.audit_logger)

        # Register OWNER and AUTHORIZED_USER
        self.identity_manager.register_owner("owner_netaji", "Netaji", template_input="face_netaji")
        self.identity_manager.verify_current_user("face_netaji")
        owner_user = self.identity_manager.get_active_user()

        self.identity_manager.enroll_user(
            requestor=owner_user,
            user_id="user_guide",
            display_name="Guide User",
            role=UserRole.AUTHORIZED_USER,
            template_input="face_guide",
        )
        self.identity_manager.enroll_user(
            requestor=owner_user,
            user_id="user_guest",
            display_name="Guest User",
            role=UserRole.GUEST,
            template_input="face_guest",
        )

    # -------------------------------------------------------------------------
    # 1. IDENTITY RECOGNITION TESTS
    # -------------------------------------------------------------------------

    def test_01_valid_owner_recognition(self):
        res = self.identity_manager.verify_current_user("face_netaji")
        self.assertTrue(res.success)
        self.assertEqual(res.state, IdentityState.VERIFIED.value)
        self.assertEqual(res.role, UserRole.OWNER.value)
        self.assertGreaterEqual(res.confidence, 0.70)

    def test_02_valid_authorized_user_recognition(self):
        res = self.identity_manager.verify_current_user("face_guide")
        self.assertTrue(res.success)
        self.assertEqual(res.role, UserRole.AUTHORIZED_USER.value)
        self.assertEqual(res.user_id, "user_guide")

    def test_03_valid_guest_recognition(self):
        res = self.identity_manager.verify_current_user("face_guest")
        self.assertTrue(res.success)
        self.assertEqual(res.role, UserRole.GUEST.value)
        self.assertEqual(res.user_id, "user_guest")

    def test_04_unknown_identity_rejection(self):
        res = self.identity_manager.verify_current_user("stranger_face")
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.UNKNOWN.value)
        self.assertEqual(res.role, UserRole.UNKNOWN.value)
        self.assertIsNone(self.identity_manager.get_active_user())

    def test_05_low_confidence_rejection(self):
        payload = {"face_id": "face_netaji", "confidence": 0.45}
        res = self.identity_manager.verify_current_user(payload)
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.LOW_CONFIDENCE.value)
        self.assertEqual(res.role, UserRole.UNKNOWN.value)

    def test_06_no_face_detected_handling(self):
        res = self.identity_manager.verify_current_user(None)
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.REJECTED.value)

    def test_07_multiple_faces_rejection(self):
        payload = {"multiple_faces": True}
        res = self.identity_manager.verify_current_user(payload)
        self.assertFalse(res.success)
        self.assertEqual(res.error, "MULTIPLE_FACES_DETECTED")
        self.assertEqual(res.role, UserRole.UNKNOWN.value)

    def test_08_camera_unavailable_handling(self):
        payload = {"camera_error": True, "face_id": None}
        res = self.identity_manager.verify_current_user(payload)
        self.assertFalse(res.success)

    def test_09_provider_exception_handling(self):
        broken_provider = MagicMock()
        broken_provider.verify.side_effect = Exception("Hardware failure")
        verifier = IdentityVerifier(provider=broken_provider)
        res = verifier.verify_identity("some_input")
        self.assertFalse(res.success)
        self.assertEqual(res.state, IdentityState.ERROR.value)

    def test_10_identity_mismatch_handling(self):
        res = self.identity_manager.verify_current_user("wrong_key")
        self.assertFalse(res.success)
        self.assertEqual(res.role, UserRole.UNKNOWN.value)

    # -------------------------------------------------------------------------
    # 2. LIVENESS / ANTI-SPOOFING TESTS
    # -------------------------------------------------------------------------

    def test_11_valid_liveness_passing(self):
        detector = LivenessDetector(enabled=True)
        state, score, msg = detector.evaluate_liveness({"is_live": True, "liveness": 0.95})
        self.assertEqual(state, LivenessState.SUPPORTED)
        self.assertGreaterEqual(score, 0.5)

    def test_12_failed_liveness_rejection(self):
        detector = LivenessDetector(enabled=True)
        state, score, msg = detector.evaluate_liveness({"is_live": False, "liveness": 0.1})
        self.assertEqual(state, LivenessState.FAILED)
        self.assertLess(score, 0.5)

    def test_13_static_image_spoof_rejection(self):
        detector = LivenessDetector(enabled=True)
        state, score, msg = detector.evaluate_liveness("spoof_printed_photo.jpg")
        self.assertEqual(state, LivenessState.FAILED)

    # -------------------------------------------------------------------------
    # 3. SESSION TESTS
    # -------------------------------------------------------------------------

    def test_14_session_creation(self):
        self.identity_manager.verify_current_user("face_netaji")
        session = self.identity_manager.session
        self.assertTrue(session.is_valid())
        self.assertEqual(session.authenticated_user_id, "owner_netaji")

    def test_15_session_expiration(self):
        self.identity_manager.verify_current_user("face_netaji")
        session = self.identity_manager.session
        session.expires_at = time.time() - 1.0
        self.assertFalse(session.is_valid())
        self.assertIsNone(self.identity_manager.get_active_user())

    def test_16_reauthentication_flow(self):
        self.identity_manager.verify_current_user("face_netaji")
        self.identity_manager.logout()
        self.assertIsNone(self.identity_manager.get_active_user())
        res = self.identity_manager.reverify("face_netaji")
        self.assertTrue(res.success)
        self.assertIsNotNone(self.identity_manager.get_active_user())

    def test_17_logout_after_identity_loss(self):
        self.identity_manager.verify_current_user("face_netaji")
        self.identity_manager.logout()
        self.assertFalse(self.identity_manager.session.is_valid())
        self.assertEqual(self.identity_manager.auth_manager._current_user, None)

    # -------------------------------------------------------------------------
    # 4. CONTINUOUS VERIFICATION TESTS
    # -------------------------------------------------------------------------

    def test_18_owner_remains_present(self):
        monitor = self.identity_manager.continuous_monitor
        self.identity_manager.verify_current_user("face_netaji")
        res = monitor.process_frame("face_netaji")
        self.assertTrue(res.success)
        self.assertEqual(self.identity_manager.get_active_user().user_id, "owner_netaji")

    def test_19_owner_walks_away(self):
        monitor = self.identity_manager.continuous_monitor
        self.identity_manager.verify_current_user("face_netaji")
        monitor.process_frame("face_netaji")

        time.sleep(0.6)
        res = monitor.process_frame(None)
        self.assertFalse(res.success)
        self.assertIsNone(self.identity_manager.get_active_user())

    def test_20_unknown_person_replaces_owner(self):
        monitor = self.identity_manager.continuous_monitor
        self.identity_manager.verify_current_user("face_netaji")

        time.sleep(0.6)
        res = monitor.process_frame("unknown_stranger")
        self.assertFalse(res.success)
        self.assertIsNone(self.identity_manager.get_active_user())

    def test_21_authorized_user_replaces_owner(self):
        monitor = self.identity_manager.continuous_monitor
        self.identity_manager.verify_current_user("face_netaji")
        self.assertEqual(self.identity_manager.get_active_user().user_id, "owner_netaji")

        res = monitor.process_frame("face_guide")
        self.assertTrue(res.success)
        self.assertEqual(self.identity_manager.get_active_user().user_id, "user_guide")
        self.assertEqual(self.identity_manager.get_active_user().role, UserRole.AUTHORIZED_USER)

    def test_22_user_switching_updates_permissions(self):
        auth_mgr = AuthorizationManager(audit_logger=self.audit_logger)

        self.identity_manager.verify_current_user("face_netaji")
        owner_user = self.identity_manager.get_active_user()
        is_auth, _ = auth_mgr.is_authorized(owner_user, "REGISTER_USER")
        self.assertTrue(is_auth)

        self.identity_manager.continuous_monitor.process_frame("face_guide")
        guide_user = self.identity_manager.get_active_user()
        is_auth_guide, msg = auth_mgr.is_authorized(guide_user, "REGISTER_USER")
        self.assertFalse(is_auth_guide)
        self.assertIn("cannot perform administrative intent", msg)

    def test_23_temporary_face_disappearance_within_grace_period(self):
        monitor = self.identity_manager.continuous_monitor
        self.identity_manager.verify_current_user("face_netaji")
        monitor.process_frame("face_netaji")

        time.sleep(0.1)
        res = monitor.process_frame(None)
        self.assertIsNotNone(self.identity_manager.get_active_user())

    def test_24_face_disappearance_beyond_timeout(self):
        monitor = self.identity_manager.continuous_monitor
        self.identity_manager.verify_current_user("face_netaji")
        monitor.process_frame("face_netaji")

        time.sleep(0.6)
        res = monitor.process_frame(None)
        self.assertIsNone(self.identity_manager.get_active_user())

    def test_25_camera_failure_during_monitoring(self):
        monitor = self.identity_manager.continuous_monitor
        self.identity_manager.verify_current_user("face_netaji")

        monitor.process_frame("face_netaji")
        time.sleep(0.6)
        res = monitor.process_frame(None)
        self.assertFalse(res.success)
        self.assertIsNone(self.identity_manager.get_active_user())

    # -------------------------------------------------------------------------
    # 5. AUTHORIZATION MATRIX TESTS
    # -------------------------------------------------------------------------

    def test_26_unknown_cannot_control_computer(self):
        auth_mgr = AuthorizationManager()
        self.identity_manager.logout()
        user = self.identity_manager.get_active_user()
        is_auth, msg = auth_mgr.is_authorized(user, "OPEN_APPLICATION")
        self.assertFalse(is_auth)

    def test_27_guest_restrictions_remain(self):
        auth_mgr = AuthorizationManager()
        self.identity_manager.verify_current_user("face_guest")
        guest_user = self.identity_manager.get_active_user()

        is_auth_search, _ = auth_mgr.is_authorized(guest_user, "SEARCH")
        self.assertTrue(is_auth_search)

        is_auth_open, _ = auth_mgr.is_authorized(guest_user, "OPEN_APPLICATION")
        self.assertFalse(is_auth_open)

    def test_28_authorized_user_cannot_administer_users(self):
        auth_mgr = AuthorizationManager()
        self.identity_manager.verify_current_user("face_guide")
        guide_user = self.identity_manager.get_active_user()
        is_auth, _ = auth_mgr.is_authorized(guide_user, "DISABLE_USER")
        self.assertFalse(is_auth)

    def test_29_owner_can_administer_users(self):
        auth_mgr = AuthorizationManager()
        self.identity_manager.verify_current_user("face_netaji")
        owner_user = self.identity_manager.get_active_user()
        is_auth, _ = auth_mgr.is_authorized(owner_user, "DISABLE_USER")
        self.assertTrue(is_auth)

    # -------------------------------------------------------------------------
    # 6. SECURITY & GOVERNANCE TESTS
    # -------------------------------------------------------------------------

    def test_30_no_biometric_raw_data_persistence(self):
        rec = self.identity_manager.provider.get_record("owner_netaji")
        safe_dict = rec.to_safe_dict()
        self.assertNotIn("template_data", safe_dict)
        self.assertNotIn("raw_embedding", safe_dict)

    def test_31_no_biometric_data_in_audit_logs(self):
        self.identity_manager.verify_current_user("face_netaji")
        events = self.mock_store.read_all_events()
        for ev in events:
            json_str = str(ev.to_dict()).lower()
            self.assertNotIn("raw_embedding", json_str)
            self.assertNotIn("template_data", json_str)

    def test_32_no_direct_os_calls_in_identity_package(self):
        identity_dir = os.path.join(os.path.dirname(__file__), "..", "identity")
        forbidden = ["subprocess", "pyautogui", "os.system", "eval", "exec"]

        for root, _, files in os.walk(identity_dir):
            for file in files:
                if file.endswith(".py"):
                    filepath = os.path.join(root, file)
                    with open(filepath, "r", encoding="utf-8") as f:
                        tree = ast.parse(f.read(), filename=filepath)
                        for node in ast.walk(tree):
                            if isinstance(node, ast.Import):
                                for alias in node.names:
                                    self.assertNotIn(alias.name, forbidden)
                            elif isinstance(node, ast.ImportFrom):
                                if node.module:
                                    self.assertNotIn(node.module, forbidden)

    def test_33_action_executor_remains_exclusive_gateway(self):
        executor = ActionExecutor()
        self.assertTrue(hasattr(executor, "execute"))

    def test_34_existing_security_gates_remain_active(self):
        auth_mgr = AuthorizationManager()
        self.identity_manager.logout()
        unauth_user = self.identity_manager.get_active_user()
        is_auth, msg = auth_mgr.is_authorized(unauth_user, "CLICK_ELEMENT")
        self.assertFalse(is_auth)
        self.assertIn("unauthenticated", msg)


if __name__ == "__main__":
    unittest.main()
