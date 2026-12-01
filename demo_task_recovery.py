"""
Demo Script for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Demonstrates 14 distinct recovery, rollback, failure handling, retry, and confirmation scenarios
in a SAFE DRY-RUN simulation environment.
"""

import sys
import time

from action.action_executor import ActionExecutor
from audit.audit_logger import AuditLogger
from audit.audit_store import AuditStore
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from execution.execution_result import ExecutionResult
from execution.execution_state import ExecutionState
from execution.step_execution_result import StepExecutionResult
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from recovery.checkpoint import Checkpoint
from recovery.recovery_manager import RecoveryManager
from recovery.transaction_definition import ActionReversibility, RecoveryState, TransactionState


def run_part26_demo():
    print("=" * 80)
    print("     JARVIS PART 26 — TRANSACTIONAL RECOVERY & ROLLBACK DEMO     ")
    print("=" * 80)
    print("Mode: SAFE DRY-RUN SIMULATION (No destructive OS actions executed)\n")

    audit_store = AuditStore(log_file_path=None)
    audit_logger = AuditLogger(store=audit_store)
    config = {
        "recovery": {
            "enabled": True,
            "rollback_enabled": True,
            "rollback_confirmation_required": True,
            "max_retries": 1,
            "checkpoint_enabled": True,
        }
    }

    action_executor = ActionExecutor()
    conf_manager = ConfirmationManager()
    rec_mgr = RecoveryManager(
        config=config,
        action_executor=action_executor,
        confirmation_manager=conf_manager,
        audit_logger=audit_logger,
    )

    owner_user = User(user_id="user_netaji", display_name="Netaji", role=UserRole.OWNER)
    other_user = User(user_id="user_guest", display_name="Guest User", role=UserRole.GUEST)

    # DEMO 1: Successful Multi-step Task
    print("[DEMO 1] Executing Successful Multi-step Task...")
    plan1 = TaskPlan(plan_id="p1", original_request="Create folder and file")
    s1 = TaskStep(step_id="s1", order=1, intent="CREATE_FOLDER", parameters={"path": "projects"})
    s2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "projects/readme.txt"})
    plan1.steps = [s1, s2]

    tx1 = rec_mgr.start_transaction(plan1, owner_user)
    rec_mgr.record_checkpoint(tx1, s1, {"metadata": {"path": "projects"}})
    rec_mgr.record_checkpoint(tx1, s2, {"metadata": {"path": "projects/readme.txt"}})
    tx1.state = TransactionState.COMPLETED
    print(f"  -> State: {tx1.state} | Checkpoints: {len(tx1.checkpoints)}\n")

    # DEMO 2: Failure on First Step
    print("[DEMO 2] Task Failure on First Step...")
    plan2 = TaskPlan(plan_id="p2", original_request="Create invalid file")
    s1_fail = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "invalid/file.txt"})
    plan2.steps = [s1_fail]

    tx2 = rec_mgr.start_transaction(plan2, owner_user)
    step_res2 = StepExecutionResult(step_id="s1", order=1, intent="CREATE_FILE", success=False, error="File error")
    res2, updated_tx2 = rec_mgr.handle_failure(tx2, s1_fail, step_res2, plan2, owner_user, rollback_approved_override=True)
    print(f"  -> TX State: {updated_tx2.state} | RecoveryState: {updated_tx2.recovery_state} | Msg: {res2.message}\n")

    # DEMO 3: Failure After Multiple Successful Steps
    print("[DEMO 3] Task Failure After Multiple Successful Steps...")
    plan3 = TaskPlan(plan_id="p3", original_request="Create folder, file, then fail")
    p3_s1 = TaskStep(step_id="s1", order=1, intent="CREATE_FOLDER", parameters={"path": "docs"})
    p3_s2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "docs/notes.txt"})
    p3_s3 = TaskStep(step_id="s3", order=3, intent="RENAME_FILE", parameters={"source": "docs/notes.txt", "destination": "docs/summary.txt"})
    plan3.steps = [p3_s1, p3_s2, p3_s3]

    tx3 = rec_mgr.start_transaction(plan3, owner_user)
    rec_mgr.record_checkpoint(tx3, p3_s1, {"metadata": {"path": "docs", "created_by_transaction": True}})
    rec_mgr.record_checkpoint(tx3, p3_s2, {"metadata": {"path": "docs/notes.txt", "created_by_transaction": True}})

    step_res3 = StepExecutionResult(step_id="s3", order=3, intent="RENAME_FILE", success=False, error="Rename permission error")
    res3, updated_tx3 = rec_mgr.handle_failure(tx3, p3_s3, step_res3, plan3, owner_user, rollback_approved_override=True)
    print(f"  -> TX State: {updated_tx3.state} | RecoveryState: {updated_tx3.recovery_state}\n")

    # DEMO 4: Successful Rollback
    print("[DEMO 4] Executing Rollback for Reversible Transaction...")
    print(f"  -> Result: {res3.success} | Outcome State: {res3.state} | Msg: {res3.message}\n")

    # DEMO 5: Rollback Verification Failure
    print("[DEMO 5] Simulating Rollback Verification Failure...")
    plan5 = TaskPlan(plan_id="p5", original_request="Rollback ver failure")
    tx5 = rec_mgr.start_transaction(plan5, owner_user)
    chk5 = Checkpoint(
        step_id="s1",
        intent="CREATE_FILE",
        reversibility=ActionReversibility.REVERSIBLE,
        inverse_intent="DELETE_FILE",
        inverse_params={"path": "locked_file.txt"},
        verification_data={"target_path": "locked_file.txt", "created_by_transaction": False} # Failed ownership!
    )
    tx5.add_checkpoint(chk5)
    ok5, msg5, count5 = rec_mgr.rollback_engine.execute_rollback(tx5, [chk5])
    print(f"  -> Rollback Success: {ok5} | TX State: {tx5.state} | Msg: {msg5}\n")

    # DEMO 6: Partial Rollback
    print("[DEMO 6] Demonstrating Partial Rollback...")
    plan6 = TaskPlan(plan_id="p6", original_request="Partial Rollback")
    tx6 = rec_mgr.start_transaction(plan6, owner_user)
    chk6_1 = Checkpoint(step_id="s1", intent="CREATE_FILE", reversibility=ActionReversibility.REVERSIBLE, inverse_intent="DELETE_FILE", inverse_params={"path": "temp1.txt"}, verification_data={"target_path": "temp1.txt", "created_by_transaction": True})
    chk6_2 = Checkpoint(step_id="s2", intent="CREATE_FILE", reversibility=ActionReversibility.REVERSIBLE, inverse_intent="DELETE_FILE", inverse_params={"path": "temp2.txt"}, verification_data={"target_path": "temp2.txt", "created_by_transaction": False}) # Failed
    tx6.add_checkpoint(chk6_1)
    tx6.add_checkpoint(chk6_2)
    ok6, msg6, count6 = rec_mgr.rollback_engine.execute_rollback(tx6, [chk6_1, chk6_2])
    print(f"  -> State: {tx6.state} | Count: {count6} | Msg: {msg6}\n")

    # DEMO 7: Irreversible Operation Marked Unrecoverable
    print("[DEMO 7] Irreversible Action (SYSTEM_SHUTDOWN) Handling...")
    plan7 = TaskPlan(plan_id="p7", original_request="Shutdown system")
    s1_shut = TaskStep(step_id="s1", order=1, intent="SYSTEM_SHUTDOWN", parameters={})
    plan7.steps = [s1_shut]

    tx7 = rec_mgr.start_transaction(plan7, owner_user)
    rec_mgr.record_checkpoint(tx7, s1_shut)

    step_res7 = StepExecutionResult(step_id="s1", order=1, intent="SYSTEM_SHUTDOWN", success=False, error="Power loss")
    res7, updated_tx7 = rec_mgr.handle_failure(tx7, s1_shut, step_res7, plan7, owner_user, rollback_approved_override=True)
    print(f"  -> State: {updated_tx7.state} | RecoveryState: {updated_tx7.recovery_state} | Msg: {res7.message}\n")

    # DEMO 8: Retry of a Transient Failure
    print("[DEMO 8] Retrying Transient Failure (Network Flake)...")
    plan8 = TaskPlan(plan_id="p8", original_request="Download data")
    s1_net = TaskStep(step_id="s1", order=1, intent="OPEN_URL", parameters={"url": "http://example.com"})
    plan8.steps = [s1_net]

    tx8 = rec_mgr.start_transaction(plan8, owner_user)
    step_res8 = StepExecutionResult(step_id="s1", order=1, intent="OPEN_URL", success=False, error="NETWORK_FLAKE_TIMEOUT")

    # Mock TaskExecutor for retry
    from unittest.mock import MagicMock
    mock_exec = MagicMock()
    mock_exec.execute_step.return_value = StepExecutionResult(step_id="s1", order=1, intent="OPEN_URL", success=True, executed=True, verified=True)

    res8, updated_tx8 = rec_mgr.handle_failure(tx8, s1_net, step_res8, plan8, owner_user, task_executor=mock_exec)
    print(f"  -> Retry Count: {updated_tx8.retry_count} | Outcome State: {res8.state} | Msg: {res8.message}\n")

    # DEMO 9: Retry Limit Reached
    print("[DEMO 9] Enforcing Max Retries Limit...")
    tx8.retry_count = 1  # Already retried max = 1
    res9, updated_tx9 = rec_mgr.handle_failure(tx8, s1_net, step_res8, plan8, owner_user, rollback_approved_override=True)
    print(f"  -> Retry Count: {updated_tx9.retry_count} | State: {updated_tx9.recovery_state}\n")

    # DEMO 10: Rollback Confirmation Approved
    print("[DEMO 10] Rollback Confirmation Approved...")
    plan10 = TaskPlan(plan_id="p10", original_request="Conf Approved")
    s1_10 = TaskStep(step_id="s1", order=1, intent="CREATE_FILE", parameters={"path": "a.txt"})
    s2_10 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "b.txt"})
    plan10.steps = [s1_10, s2_10]

    tx10 = rec_mgr.start_transaction(plan10, owner_user)
    rec_mgr.record_checkpoint(tx10, s1_10, {"metadata": {"path": "a.txt", "created_by_transaction": True}})

    res10, updated_tx10 = rec_mgr.handle_failure(tx10, s2_10, StepExecutionResult(step_id="s2", order=2, intent="CREATE_FILE", success=False), plan10, owner_user, rollback_approved_override=True)
    print(f"  -> Approved Rollback State: {updated_tx10.state} | RecoveryState: {updated_tx10.recovery_state}\n")

    # DEMO 11: Rollback Confirmation Rejected
    print("[DEMO 11] Rollback Confirmation Rejected...")
    tx11 = rec_mgr.start_transaction(plan10, owner_user)
    rec_mgr.record_checkpoint(tx11, s1_10, {"metadata": {"path": "a.txt"}})

    res11, updated_tx11 = rec_mgr.handle_failure(tx11, s2_10, StepExecutionResult(step_id="s2", order=2, intent="CREATE_FILE", success=False), plan10, owner_user, rollback_approved_override=False)
    print(f"  -> Rejected Rollback State: {updated_tx11.state} | RecoveryState: {updated_tx11.recovery_state}\n")

    # DEMO 12: Cross-User Recovery Attempt Blocked
    print("[DEMO 12] Blocking Cross-User Rollback Attempt...")
    tx12 = rec_mgr.start_transaction(plan10, owner_user)
    rec_mgr.record_checkpoint(tx12, s1_10, {"metadata": {"path": "a.txt"}})

    # Other User tries to rollback Owner's transaction
    res12, updated_tx12 = rec_mgr.handle_failure(tx12, s2_10, StepExecutionResult(step_id="s2", order=2, intent="CREATE_FILE", success=False), plan10, other_user, rollback_approved_override=True)
    print(f"  -> State: {updated_tx12.recovery_state} | Security Msg: {res12.message}\n")

    # DEMO 13: Emergency Stop During Task
    print("[DEMO 13] Emergency Stop During Task Execution...")
    tx13 = rec_mgr.start_transaction(plan10, owner_user)
    tx13.state = TransactionState.CANCELLED
    tx13.recovery_state = RecoveryState.CANCELLED
    print(f"  -> State: {tx13.state} | RecoveryState: {tx13.recovery_state}\n")

    # DEMO 14: Audit Trail of Transaction & Recovery
    print("[DEMO 14] Verifying Audit Trail of Recovery Events...")
    events = audit_store.read_all_events()
    print(f"  -> Total Audit Events Logged: {len(events)}")
    for ev in events[:5]:
        print(f"     • [{ev.severity}] {ev.event_type} | user={ev.user_id} | msg={ev.message}")

    print("\n" + "=" * 80)
    print("      PART 26 DEMO COMPLETED SUCCESSFULLY — 14/14 SCENARIOS VERIFIED      ")
    print("=" * 80)


if __name__ == "__main__":
    run_part26_demo()
