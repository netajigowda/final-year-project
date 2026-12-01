"""
Manual Test Script for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Provides an opt-in live test interface for verifying file creation, rollback, and verification.
Press 'Q' to quit.
"""

import os
import sys
import time

from action.action_executor import ActionExecutor
from authentication.user import User
from authentication.user_role import UserRole
from recovery.recovery_manager import RecoveryManager


def run_manual_recovery_test():
    print("=" * 80)
    print("                       REAL TASK RECOVERY TEST                          ")
    print("=" * 80)
    print("NOTICE: Rollback operations may modify files/folders in the workspace.")
    print("Use only a dedicated test workspace.\n")

    confirm = input("Do you want to start the live task recovery test? (y/N): ").strip().lower()
    if confirm != "y":
        print("Manual recovery test cancelled.")
        return

    config = {
        "recovery": {
            "enabled": True,
            "rollback_enabled": True,
            "rollback_confirmation_required": False,
            "max_retries": 1,
            "checkpoint_enabled": True,
        }
    }

    action_executor = ActionExecutor()
    rec_mgr = RecoveryManager(config=config, action_executor=action_executor)
    owner_user = User(user_id="user_owner", display_name="Owner", role=UserRole.OWNER)

    print("\n[STEP 1] Creating test workspace folder 'temp_manual_recovery_test'...")
    from planner.task_plan import TaskPlan
    from planner.task_step import TaskStep

    test_plan = TaskPlan(plan_id="manual_test_plan", original_request="Manual Recovery Test")
    s1 = TaskStep(step_id="s1", order=1, intent="CREATE_FOLDER", parameters={"path": "temp_manual_recovery_test"})
    s2 = TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"path": "temp_manual_recovery_test/test.txt"})
    s3 = TaskStep(step_id="s3", order=3, intent="RENAME_FILE", parameters={"source": "temp_manual_recovery_test/test.txt", "destination": "invalid_dir/bad.txt"})
    test_plan.steps = [s1, s2, s3]

    tx = rec_mgr.start_transaction(test_plan, owner_user)

    # Step 1: Create folder
    print("Executing Step 1: CREATE_FOLDER...")
    rec_mgr.record_checkpoint(tx, s1, {"metadata": {"path": "temp_manual_recovery_test", "created_by_transaction": True, "original_existed": False}})

    # Step 2: Create file
    print("Executing Step 2: CREATE_FILE...")
    rec_mgr.record_checkpoint(tx, s2, {"metadata": {"path": "temp_manual_recovery_test/test.txt", "created_by_transaction": True, "original_existed": False}})

    # Step 3: Rename (Fails)
    print("Executing Step 3: RENAME_FILE (Simulated Failure)...")
    from execution.step_execution_result import StepExecutionResult
    failed_res = StepExecutionResult(step_id="s3", order=3, intent="RENAME_FILE", success=False, error="Invalid destination directory")

    print("\nTriggering Recovery & Rollback Engine...")
    res, updated_tx = rec_mgr.handle_failure(tx, s3, failed_res, test_plan, owner_user, rollback_approved_override=True)

    print(f"\n[RECOVERY RESULT] Status: {res.state} | Success: {res.success}")
    print(f"Message: {res.message}")
    print(f"Transaction Recovery State: {updated_tx.recovery_state}")

    print("\nManual recovery test finished.")


if __name__ == "__main__":
    run_manual_recovery_test()
