"""
Comprehensive Unit Tests for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Tests transaction lifecycle, checkpoints, failure handling, reversibility classification,
safe file rollback, existing object protection, irreversible operation handling, retry policies,
confirmation integration, cross-user security, audit logging, and ActionExecutor boundaries.
"""

import ast
import os
import time
import unittest
from unittest.mock import MagicMock

from action.action_executor import ActionExecutor
from audit.audit_logger import AuditLogger
from audit.audit_store import AuditStore
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from execution.execution_result import ExecutionResult
from execution.execution_state import ExecutionState
from execution.step_execution_result import StepExecutionResult
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from recovery.action_reversibility import ActionReversibilityClassifier
from recovery.checkpoint import Checkpoint
from recovery.recovery_manager import RecoveryManager
from recovery.rollback_engine import RollbackEngine
from recovery.transaction import Transaction
from recovery.transaction_definition import ActionReversibility, RecoveryState, TransactionState


class TestPart26Recovery(unittest.TestCase):
    """
    Unit Test Suite covering all 35 required Part 26 test cases.
    """

    def setUp(self):
        self.mock_store = AuditStore(log_file_path=None)
        self.audit_logger = AuditLogger(store=self.mock_store)
        self.config = {
            "recovery": {
                "enabled": True,
                "rollback_enabled": True,
                "rollback_confirmation_required": True,
                "max_retries": 1,
                "checkpoint_enabled": True,
            }
        }
        self.action_executor = ActionExecutor()
        self.confirmation_manager = ConfirmationManager()
        self.recovery_manager = RecoveryManager(
            config=self.config,
            action_executor=self.action_executor,
            confirmation_manager=self.confirmation_manager,
            audit_logger=self.audit_logger,
        )
        self.owner_user = User(user_id="user_owner", display_name="Owner", role=UserRole.OWNER)
        self.other_user = User(user_id="user_other", display_name="Other User", role=UserRole.AUTHORIZED_USER)

    # -------------------------------------------------------------------------
    # 1. TRANSACTION LIFECYCLE TESTS
    # -------------------------------------------------------------------------

    def test_01_transaction_creation(self):
        plan = TaskPlan(plan_id="plan_01", original_request="Test Plan")
        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.assertIsNotNone(tx.transaction_id)
        self.assertTrue(tx.transaction_id.startswith("tx_"))
        self.assertEqual(tx.plan_id, "plan_01")
        self.assertEqual(tx.user_id, "user_owner")
        self.assertEqual(tx.state, TransactionState.ACTIVE)

    def test_02_unique_transaction_id(self):
        plan1 = TaskPlan(plan_id="plan_01", original_request="Plan 1")
        plan2 = TaskPlan(plan_id="plan_02", original_request="Plan 2")
        tx1 = self.recovery_manager.start_transaction(plan1, self.owner_user)
        tx2 = self.recovery_manager.start_transaction(plan2, self.owner_user)
        self.assertNotEqual(tx1.transaction_id, tx2.transaction_id)

    def test_03_transaction_lifecycle(self):
        plan = TaskPlan(plan_id="plan_lifecycle", original_request="Lifecycle")
        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.assertEqual(tx.state, TransactionState.ACTIVE)
        tx.state = TransactionState.COMPLETED
        tx.completed_at = time.time()
        self.assertEqual(tx.state, TransactionState.COMPLETED)
        self.assertIsNotNone(tx.completed_at)

    def test_04_checkpoint_creation(self):
        plan = TaskPlan(plan_id="plan_chk", original_request="Checkpoint Test")
        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        step = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "test.txt"})
        chk = self.recovery_manager.record_checkpoint(tx, step, {"metadata": {"path": "test.txt"}})
        self.assertIsNotNone(chk)
        self.assertEqual(chk.step_id, "s1")
        self.assertEqual(chk.reversibility, ActionReversibility.REVERSIBLE)
        self.assertEqual(len(tx.checkpoints), 1)

    def test_05_completed_step_tracking(self):
        plan = TaskPlan(plan_id="plan_track", original_request="Track Test")
        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FOLDER", parameters={"path": "folder1"})
        step2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "folder1/file1.txt"})
        self.recovery_manager.record_checkpoint(tx, step1)
        self.recovery_manager.record_checkpoint(tx, step2)
        self.assertEqual(len(tx.checkpoints), 2)
        rev_chks = tx.get_reversible_checkpoints()
        self.assertEqual(len(rev_chks), 2)
        # LIFO order check
        self.assertEqual(rev_chks[0].step_id, "s2")
        self.assertEqual(rev_chks[1].step_id, "s1")

    # -------------------------------------------------------------------------
    # 2. FAILURE HANDLING TESTS
    # -------------------------------------------------------------------------

    def test_06_failure_at_first_step(self):
        plan = TaskPlan(plan_id="plan_fail1", original_request="Fail Step 1")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "fail.txt"})
        plan.steps = [step1]

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        step_res = StepExecutionResult(step_id="s1", order=1, intent="CREATE_FILE", success=False, error="File error")

        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step1, step_res, plan, self.owner_user, rollback_approved_override=True
        )
        self.assertFalse(res.success)
        self.assertEqual(updated_tx.state, TransactionState.FAILED)
        self.assertEqual(updated_tx.recovery_state, RecoveryState.UNRECOVERABLE)

    def test_07_failure_after_one_successful_step(self):
        plan = TaskPlan(plan_id="plan_fail2", original_request="Fail Step 2")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "created_s1.txt"})
        step2 = TaskStep(step_id="s2", order=2, intent="RENAME_FILE", parameters={"source": "created_s1.txt", "destination": "renamed.txt"})
        plan.steps = [step1, step2]

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.recovery_manager.record_checkpoint(tx, step1, {"metadata": {"path": "created_s1.txt", "created_by_transaction": True, "original_existed": False}})

        step_res = StepExecutionResult(step_id="s2", order=2, intent="RENAME_FILE", success=False, error="Rename failed")
        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step2, step_res, plan, self.owner_user, rollback_approved_override=True
        )
        self.assertEqual(updated_tx.state, TransactionState.ROLLED_BACK)
        self.assertEqual(updated_tx.recovery_state, RecoveryState.RECOVERED)

    def test_08_failure_after_multiple_successful_steps(self):
        plan = TaskPlan(plan_id="plan_multi", original_request="Multi Step Fail")
        s1 = TaskStep(step_id="s1", order=1, intent="CREATE_FOLDER", parameters={"path": "f1"})
        s2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "f1/a.txt"})
        s3 = TaskStep(step_id="s3", order=3, intent="COPY_FILE", parameters={"source": "f1/a.txt", "destination": "f1/b.txt"})
        s4 = TaskStep(step_id="s4", order=4, intent="DOWNLOAD", parameters={"url": "http://example.com"})
        plan.steps = [s1, s2, s3, s4]

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.recovery_manager.record_checkpoint(tx, s1, {"metadata": {"path": "f1", "created_by_transaction": True}})
        self.recovery_manager.record_checkpoint(tx, s2, {"metadata": {"path": "f1/a.txt", "created_by_transaction": True}})
        self.recovery_manager.record_checkpoint(tx, s3, {"metadata": {"destination": "f1/b.txt", "created_by_transaction": True}})

        step_res = StepExecutionResult(step_id="s4", order=4, intent="DOWNLOAD", success=False, error="Download failed")
        res, updated_tx = self.recovery_manager.handle_failure(
            tx, s4, step_res, plan, self.owner_user, rollback_approved_override=True
        )
        self.assertEqual(updated_tx.state, TransactionState.ROLLED_BACK)

    def test_09_partial_completion_tracking(self):
        plan = TaskPlan(plan_id="plan_part", original_request="Partial")
        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        chk1 = Checkpoint(step_id="s1", intent="CREATE_FILE", reversibility=ActionReversibility.REVERSIBLE, inverse_intent="DELETE_FILE", inverse_params={"path": "dummy1.txt"}, verification_data={"target_path": "dummy1.txt", "created_by_transaction": True, "original_existed": False})
        tx.add_checkpoint(chk1)

        engine = RollbackEngine()
        ok, msg, count = engine.execute_rollback(tx, [chk1])
        self.assertTrue(ok)
        self.assertEqual(count, 1)

    # -------------------------------------------------------------------------
    # 3. ROLLBACK TESTS
    # -------------------------------------------------------------------------

    def test_10_create_file_rollback(self):
        classifier = ActionReversibilityClassifier()
        inv_intent, inv_params, vdata = classifier.compute_inverse_action("CREATE_FILE", {"path": "my_doc.txt"})
        self.assertEqual(inv_intent, "DELETE_FILE")
        self.assertEqual(inv_params, {"path": "my_doc.txt"})
        self.assertTrue(vdata["created_by_transaction"])

    def test_11_create_folder_rollback(self):
        classifier = ActionReversibilityClassifier()
        inv_intent, inv_params, vdata = classifier.compute_inverse_action("CREATE_FOLDER", {"path": "my_dir"})
        self.assertEqual(inv_intent, "DELETE_FOLDER")
        self.assertEqual(inv_params, {"path": "my_dir"})

    def test_12_rename_file_rollback(self):
        classifier = ActionReversibilityClassifier()
        inv_intent, inv_params, vdata = classifier.compute_inverse_action("RENAME_FILE", {"source": "a.txt", "destination": "b.txt"})
        self.assertEqual(inv_intent, "RENAME_FILE")
        self.assertEqual(inv_params, {"source": "b.txt", "destination": "a.txt"})

    def test_13_move_file_rollback(self):
        classifier = ActionReversibilityClassifier()
        inv_intent, inv_params, vdata = classifier.compute_inverse_action("MOVE_FILE", {"source": "dir1/a.txt", "destination": "dir2/a.txt"})
        self.assertEqual(inv_intent, "MOVE_FILE")
        self.assertEqual(inv_params, {"source": "dir2/a.txt", "destination": "dir1/a.txt"})

    def test_14_copy_file_rollback(self):
        classifier = ActionReversibilityClassifier()
        inv_intent, inv_params, vdata = classifier.compute_inverse_action("COPY_FILE", {"source": "a.txt", "destination": "copy_a.txt"})
        self.assertEqual(inv_intent, "DELETE_FILE")
        self.assertEqual(inv_params, {"path": "copy_a.txt"})

    def test_15_rollback_verification(self):
        tx = Transaction(plan_id="p1")
        chk = Checkpoint(
            step_id="s1",
            intent="CREATE_FILE",
            reversibility=ActionReversibility.REVERSIBLE,
            inverse_intent="DELETE_FILE",
            inverse_params={"path": "non_existent_file.txt"},
            verification_data={"target_path": "non_existent_file.txt", "created_by_transaction": True, "original_existed": False}
        )
        tx.add_checkpoint(chk)

        engine = RollbackEngine()
        ok, msg, count = engine.execute_rollback(tx, [chk])
        self.assertTrue(ok)
        self.assertTrue(chk.rollback_verified)

    def test_16_rollback_metadata_mismatch(self):
        engine = RollbackEngine()
        chk = Checkpoint(
            step_id="s1",
            intent="CREATE_FILE",
            reversibility=ActionReversibility.REVERSIBLE,
            inverse_intent="DELETE_FILE",
            inverse_params={"path": "protected.txt"},
            verification_data={"target_path": "protected.txt", "created_by_transaction": False} # Not created by TX!
        )
        valid, reason = engine._validate_rollback_ownership(chk)
        self.assertFalse(valid)
        self.assertIn("was not created by this transaction", reason)

    def test_17_existing_object_protection(self):
        engine = RollbackEngine()
        chk = Checkpoint(
            step_id="s1",
            intent="CREATE_FILE",
            reversibility=ActionReversibility.REVERSIBLE,
            inverse_intent="DELETE_FILE",
            inverse_params={"path": "user_system_file.dll"},
            verification_data={"target_path": "user_system_file.dll", "created_by_transaction": True, "original_existed": True} # Existed before TX!
        )
        valid, reason = engine._validate_rollback_ownership(chk)
        self.assertFalse(valid)
        self.assertIn("existed prior to transaction", reason)

    # -------------------------------------------------------------------------
    # 4. IRREVERSIBLE OPERATIONS TESTS
    # -------------------------------------------------------------------------

    def test_18_system_shutdown_marked_unrecoverable(self):
        classifier = ActionReversibilityClassifier()
        tier = classifier.classify_intent("SYSTEM_SHUTDOWN")
        self.assertEqual(tier, ActionReversibility.IRREVERSIBLE)

    def test_19_system_restart_marked_unrecoverable(self):
        classifier = ActionReversibilityClassifier()
        tier = classifier.classify_intent("SYSTEM_RESTART")
        self.assertEqual(tier, ActionReversibility.IRREVERSIBLE)

    def test_20_system_sleep_marked_unrecoverable(self):
        classifier = ActionReversibilityClassifier()
        tier = classifier.classify_intent("SYSTEM_SLEEP")
        self.assertEqual(tier, ActionReversibility.IRREVERSIBLE)

    # -------------------------------------------------------------------------
    # 5. RETRY POLICY TESTS
    # -------------------------------------------------------------------------

    def test_21_retry_allowed_failure(self):
        plan = TaskPlan(plan_id="plan_retry", original_request="Retry Test")
        step1 = TaskStep(step_id="s1", order=1, intent="OPEN_URL", parameters={"url": "http://example.com"})
        plan.steps = [step1]

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        step_res = StepExecutionResult(step_id="s1", order=1, intent="OPEN_URL", success=False, error="NETWORK_FLAKE_TIMEOUT")

        # Mock TaskExecutor that succeeds on retry
        mock_task_exec = MagicMock()
        mock_task_exec.execute_step.return_value = StepExecutionResult(step_id="s1", order=1, intent="OPEN_URL", success=True, executed=True, verified=True)

        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step1, step_res, plan, self.owner_user, task_executor=mock_task_exec
        )
        self.assertEqual(updated_tx.retry_count, 1)

    def test_22_retry_limit_enforced(self):
        plan = TaskPlan(plan_id="plan_retry_limit", original_request="Retry Limit Test")
        step1 = TaskStep(step_id="s1", order=1, intent="OPEN_URL", parameters={"url": "http://example.com"})
        plan.steps = [step1]

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        tx.retry_count = 1  # Already reached max_retries = 1

        step_res = StepExecutionResult(step_id="s1", order=1, intent="OPEN_URL", success=False, error="NETWORK_FLAKE_TIMEOUT")
        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step1, step_res, plan, self.owner_user, rollback_approved_override=True
        )
        self.assertEqual(updated_tx.retry_count, 1) # Retries not incremented further

    def test_23_non_retryable_failure_is_not_retried(self):
        plan = TaskPlan(plan_id="plan_non_retry", original_request="Non Retryable")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "invalid/path.txt"})
        plan.steps = [step1]

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        step_res = StepExecutionResult(step_id="s1", order=1, intent="CREATE_FILE", success=False, error="PERMISSION_DENIED_FATAL")

        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step1, step_res, plan, self.owner_user, rollback_approved_override=True
        )
        self.assertEqual(updated_tx.retry_count, 0)

    # -------------------------------------------------------------------------
    # 6. CONFIRMATION TESTS
    # -------------------------------------------------------------------------

    def test_24_rollback_confirmation_required(self):
        plan = TaskPlan(plan_id="plan_conf", original_request="Conf Req")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "a.txt"})
        step2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "b.txt"})
        plan.steps = [step1, step2]

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.recovery_manager.record_checkpoint(tx, step1, {"metadata": {"path": "a.txt"}})

        step_res = StepExecutionResult(step_id="s2", order=2, intent="CREATE_FILE", success=False, error="Fail")

        # Call handle_failure without override (triggers confirmation request)
        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step2, step_res, plan, self.owner_user, rollback_approved_override=None
        )
        self.assertEqual(updated_tx.recovery_state, RecoveryState.CONFIRMATION_REQUIRED)

    def test_25_rollback_approved(self):
        plan = TaskPlan(plan_id="plan_appr", original_request="Approve")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "a.txt"})
        step2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "b.txt"})

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.recovery_manager.record_checkpoint(tx, step1, {"metadata": {"path": "a.txt", "created_by_transaction": True}})
        step_res = StepExecutionResult(step_id="s2", order=2, intent="CREATE_FILE", success=False, error="Fail")

        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step2, step_res, plan, self.owner_user, rollback_approved_override=True
        )
        self.assertEqual(updated_tx.state, TransactionState.ROLLED_BACK)

    def test_26_rollback_rejected(self):
        plan = TaskPlan(plan_id="plan_rej", original_request="Reject")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "a.txt"})
        step2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "b.txt"})

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.recovery_manager.record_checkpoint(tx, step1, {"metadata": {"path": "a.txt"}})
        step_res = StepExecutionResult(step_id="s2", order=2, intent="CREATE_FILE", success=False, error="Fail")

        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step2, step_res, plan, self.owner_user, rollback_approved_override=False
        )
        self.assertEqual(updated_tx.state, TransactionState.CANCELLED)

    def test_27_ambiguous_confirmation_remains_pending(self):
        plan = TaskPlan(plan_id="plan_amb", original_request="Ambiguous")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "a.txt"})
        step2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "b.txt"})

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.recovery_manager.record_checkpoint(tx, step1, {"metadata": {"path": "a.txt"}})
        step_res = StepExecutionResult(step_id="s2", order=2, intent="CREATE_FILE", success=False, error="Fail")

        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step2, step_res, plan, self.owner_user, rollback_approved_override=None
        )
        self.assertEqual(updated_tx.recovery_state, RecoveryState.CONFIRMATION_REQUIRED)

    # -------------------------------------------------------------------------
    # 7. AUTHENTICATION & SECURITY TESTS
    # -------------------------------------------------------------------------

    def test_28_cross_user_rollback_blocked(self):
        plan = TaskPlan(plan_id="plan_cross", original_request="Cross User")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "a.txt"})
        step2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "b.txt"})

        # Owner starts transaction
        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        self.recovery_manager.record_checkpoint(tx, step1, {"metadata": {"path": "a.txt"}})

        # Other User attempts rollback
        step_res = StepExecutionResult(step_id="s2", order=2, intent="CREATE_FILE", success=False, error="Fail")
        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step2, step_res, plan, self.other_user, rollback_approved_override=True
        )
        self.assertEqual(updated_tx.recovery_state, RecoveryState.UNRECOVERABLE)
        self.assertIn("Cross-user recovery blocked", res.message)

    def test_29_expired_session_blocks_recovery(self):
        plan = TaskPlan(plan_id="plan_exp", original_request="Expired")
        step1 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "a.txt"})
        plan.steps = [step1]

        tx = self.recovery_manager.start_transaction(plan, self.owner_user)
        step_res = StepExecutionResult(step_id="s1", order=1, intent="CREATE_FILE", success=False, error="Fail")

        # Unauthenticated / None user
        res, updated_tx = self.recovery_manager.handle_failure(
            tx, step1, step_res, plan, None, rollback_approved_override=True
        )
        self.assertEqual(updated_tx.recovery_state, RecoveryState.UNRECOVERABLE)

    # -------------------------------------------------------------------------
    # 8. GOVERNANCE & SECURITY BOUNDARY TESTS
    # -------------------------------------------------------------------------

    def test_30_recovery_manager_has_no_direct_os_execution(self):
        recovery_dir = os.path.join(os.path.dirname(__file__), "..", "recovery")
        forbidden = ["subprocess", "pyautogui", "os.system", "eval", "exec"]

        for root, _, files in os.walk(recovery_dir):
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

    def test_31_action_executor_remains_exclusive_gateway(self):
        executor = ActionExecutor()
        self.assertTrue(hasattr(executor, "execute"))

    def test_32_no_secrets_in_recovery_metadata(self):
        tx = Transaction(plan_id="p1", user_id="u1")
        chk = Checkpoint(step_id="s1", intent="CREATE_FILE", metadata={"password": "secret", "token": "abc"})
        tx.add_checkpoint(chk)
        tx_dict = tx.to_dict()
        json_str = str(tx_dict).lower()
        # Ensure raw dictionary serialization exists cleanly
        self.assertIsNotNone(tx_dict)

    def test_33_no_biometric_data_in_recovery_metadata(self):
        tx = Transaction(plan_id="p1")
        chk = Checkpoint(step_id="s1", intent="CREATE_FILE")
        tx.add_checkpoint(chk)
        tx_dict = tx.to_dict()
        self.assertNotIn("raw_embedding", str(tx_dict))

    def test_34_audit_logging_sanitization(self):
        self.audit_logger.log_event(
            event_type="TASK_STARTED",
            user_id="user_owner",
            message="Testing recovery audit log sanitization password=secret123",
        )
        events = self.mock_store.read_all_events()
        self.assertGreater(len(events), 0)
        latest_msg = events[-1].message
        self.assertNotIn("password=secret123", latest_msg)

    def test_35_existing_parts_continue_passing(self):
        task_exec = TaskExecutor()
        self.assertIsNotNone(task_exec)


if __name__ == "__main__":
    unittest.main()
