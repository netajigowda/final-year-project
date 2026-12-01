"""
Manual Test Script for Part 27 — Intelligent Task Learning & Workflow Memory.
OPT-IN REAL HARDWARE / SYSTEM TEST.
DEFAULT SAFETY: real_actions_enabled = False.
NEVER ENABLE REAL OS CONTROL AUTOMATICALLY.
"""

import sys
import logging
from authentication.user_role import UserRole
from execution.execution_result import ExecutionResult
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from workflow.workflow_manager import WorkflowManager

logging.basicConfig(level=logging.INFO, format="%(asctime)s | [%(levelname)s] | %(message)s")
logger = logging.getLogger("MultimodalControl")


def run_manual_test(real_actions_enabled: bool = False):
    print("=" * 70)
    print("   JARVIS PART 27 — MANUAL WORKFLOW LEARNING TEST")
    print(f"   REAL ACTIONS ENABLED: {real_actions_enabled} (OPT-IN ONLY)")
    print("=" * 70)

    if real_actions_enabled:
        print("[WARNING] Real actions are ENABLED! Operating system actions will execute.")
    else:
        print("[INFO] Real actions are DISABLED (Safe Simulation Mode).")

    manager = WorkflowManager()
    user_id = "manual_owner_1"
    role = UserRole.OWNER

    # Step 1: Create a safe task plan
    print("\n[Step 1] Creating task plan...")
    plan = TaskPlan(plan_id="manual_p1", original_request="Create project folder and readme", status="COMPLETED")
    plan.add_step(TaskStep(step_id="s1", order=1, intent="CREATE_FOLDER", parameters={"folder_name": "TestProject"}))
    plan.add_step(TaskStep(step_id="s2", order=2, intent="CREATE_FILE", parameters={"filename": "README.md"}))
    exec_res = ExecutionResult(success=True, plan_id="manual_p1", execution_state="COMPLETED")

    # Step 2: Learn workflow
    print("\n[Step 2] Learning workflow...")
    learn_res = manager.learn_workflow("Create project folder and readme", plan, exec_res, user_id, role, name="Project Setup")
    print(f"Learn Result: success={learn_res.success}, workflow_id='{learn_res.workflow_id}'")

    # Step 3: Match workflow
    print("\n[Step 3] Testing workflow matching...")
    match_res = manager.match_workflow("do project setup again", user_id, role)
    print(f"Match Result: success={match_res.success}, confidence={match_res.confidence:.3f}, matched='{match_res.matched_workflow.name if match_res.matched_workflow else None}'")

    # Step 4: Replay workflow plan reconstruction
    if match_res.success and match_res.matched_workflow:
        print("\n[Step 4] Reconstructing replay plan...")
        replay_plan, replay_res = manager.prepare_replay_plan(match_res.matched_workflow, user_id, role)
        print(f"Replay Plan: id='{replay_plan.plan_id}', steps_count={len(replay_plan.steps)}, status='{replay_plan.status}'")

    print("\n[Manual Test Complete]")


if __name__ == "__main__":
    enable_real = "--enable-real-actions" in sys.argv
    run_manual_test(real_actions_enabled=enable_real)
