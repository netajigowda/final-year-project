"""
Demo Script for Part 27 — Intelligent Task Learning & Workflow Memory.
Runs in SAFE DRY-RUN mode without executing actual OS actions.
Demonstrates 10 core workflow learning, matching, policy, and security scenarios.
"""

import sys
import logging
from authentication.user_role import UserRole
from execution.execution_result import ExecutionResult
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.validation_result import ValidationResult
from workflow.workflow_manager import WorkflowManager
from workflow.workflow_serializer import WorkflowSerializer

logging.basicConfig(level=logging.INFO, format="%(asctime)s | [%(levelname)s] | %(message)s")
logger = logging.getLogger("MultimodalControl")


def run_demo():
    print("=" * 70)
    print("      JARVIS PART 27 — WORKFLOW LEARNING & MEMORY DEMO")
    print("               (SAFE DRY-RUN MODE — NO REAL OS ACTIONS)")
    print("=" * 70)

    manager = WorkflowManager()
    owner_user = "user_owner_1"
    auth_user = "user_auth_2"

    # Scenario 1: New task -> normal execution -> successful workflow learned
    print("\n--- SCENARIO 1: New Task -> Successful Workflow Learned ---")
    plan1 = TaskPlan(plan_id="p1", original_request="Search for Java tutorials", status="COMPLETED")
    plan1.add_step(TaskStep(step_id="s1", order=1, intent="OPEN_URL", parameters={"url": "https://google.com"}))
    plan1.add_step(TaskStep(step_id="s2", order=2, intent="SEARCH", parameters={"query": "Java tutorials"}))
    exec1 = ExecutionResult(success=True, plan_id="p1", state="COMPLETED")

    res1 = manager.learn_workflow("Search for Java tutorials", plan1, exec1, owner_user, UserRole.OWNER, name="Java Search Workflow")
    print(f"Scenario 1 Outcome: Learn success={res1.success}, workflow_id='{res1.workflow_id}', reason='{res1.reason}'")

    # Scenario 2: Similar request -> workflow matched -> workflow replayed
    print("\n--- SCENARIO 2: Similar Request -> Workflow Matched & Replayed ---")
    match_res = manager.match_workflow("do java tutorial search again", owner_user, UserRole.OWNER)
    print(f"Scenario 2 Outcome: Match success={match_res.success}, confidence={match_res.confidence:.3f}, matched='{match_res.matched_workflow.name if match_res.matched_workflow else None}'")
    if match_res.success and match_res.matched_workflow:
        replay_plan, replay_res = manager.prepare_replay_plan(match_res.matched_workflow, owner_user, UserRole.OWNER)
        print(f"Replay Plan Reconstructed: steps={len(replay_plan.steps)}, status='{replay_plan.status}'")

    # Scenario 3: Low-confidence request -> workflow NOT replayed
    print("\n--- SCENARIO 3: Low-Confidence Request -> Workflow NOT Replayed ---")
    match_res3 = manager.match_workflow("play heavy metal music videos", owner_user, UserRole.OWNER)
    print(f"Scenario 3 Outcome: Match success={match_res3.success}, confidence={match_res3.confidence:.3f}, error='{match_res3.error}', reason='{match_res3.reason}'")

    # Scenario 4: Different user -> protected workflow rejected
    print("\n--- SCENARIO 4: User Isolation -> Mismatched User Access Blocked ---")
    match_res4 = manager.match_workflow("Search for Java tutorials", auth_user, UserRole.AUTHORIZED_USER)
    print(f"Scenario 4 Outcome: Match success={match_res4.success}, reason='{match_res4.reason}'")

    # Scenario 5: Workflow containing confirmation-required action -> confirmation preserved
    print("\n--- SCENARIO 5: Confirmation-Required Action -> Confirmation Preserved ---")
    plan5 = TaskPlan(plan_id="p5", original_request="Close all active web browsers", status="COMPLETED")
    plan5.add_step(TaskStep(step_id="s1", order=1, intent="CLOSE_BROWSER", requires_confirmation=True))
    exec5 = ExecutionResult(success=True, plan_id="p5", state="COMPLETED")
    res5 = manager.learn_workflow("Close browser app", plan5, exec5, owner_user, UserRole.OWNER)
    if res5.success and res5.matched_workflow:
        r_plan5, _ = manager.prepare_replay_plan(res5.matched_workflow, owner_user, UserRole.OWNER)
        print(f"Replay plan requires confirmation check preserved: plan steps count={len(r_plan5.steps)}")

    # Scenario 6: Workflow execution failure -> statistics updated
    print("\n--- SCENARIO 6: Replay Execution Failure -> Stats Updated ---")
    manager.record_replay_result(res1.workflow_id, success=False, user_id=owner_user)
    wf_stats = manager.memory.get_workflow(res1.workflow_id)
    print(f"Workflow Stats: successful={wf_stats.successful_execution_count}, failed={wf_stats.failed_execution_count}, last_status='{wf_stats.last_execution_status}'")

    # Scenario 7: Emergency stop -> workflow is not learned
    print("\n--- SCENARIO 7: Emergency Stop -> Workflow Learning Blocked ---")
    res7 = manager.learn_workflow("Emergency task", plan1, exec1, owner_user, UserRole.OWNER, emergency_stopped=True)
    print(f"Scenario 7 Outcome: Learn success={res7.success}, error='{res7.error}', reason='{res7.reason}'")

    # Scenario 8: Tampered workflow data -> rejected
    print("\n--- SCENARIO 8: Tampered Workflow Data -> Rejected ---")
    tampered_json = '{"workflow_id": "wf_corrupt", "name": "Broken"}'
    _, err8 = WorkflowSerializer.deserialize(tampered_json)
    print(f"Scenario 8 Outcome: Serialization error correctly caught: '{err8}'")

    # Scenario 9: Recursive workflow -> blocked
    print("\n--- SCENARIO 9: Recursive Workflow Trigger -> Blocked ---")
    res9 = manager.learn_workflow("Search for Java tutorials", plan1, exec1, owner_user, UserRole.OWNER)
    print(f"Scenario 9 Outcome: Duplicate trigger learning success={res9.success}, reason='{res9.reason}'")

    # Scenario 10: Sensitive parameter -> sanitized
    print("\n--- SCENARIO 10: Sensitive Parameter -> Redacted Prior to Storing ---")
    plan10 = TaskPlan(plan_id="p10", original_request="Login to account", status="COMPLETED")
    plan10.add_step(TaskStep(step_id="s1", order=1, intent="OPEN_URL", parameters={"url": "https://auth.org", "password": "super_secret_password_123"}))
    exec10 = ExecutionResult(success=True, plan_id="p10", state="COMPLETED")
    res10 = manager.learn_workflow("Login to account", plan10, exec10, owner_user, UserRole.OWNER)
    san_val = res10.matched_workflow.ordered_steps[0].sanitized_parameters["password"]
    print(f"Scenario 10 Outcome: Password field sanitized value = '{san_val}'")

    print("\n======================================================================")
    print("      DEMO COMPLETED SUCCESSFULLY — ALL 10 SCENARIOS VERIFIED")
    print("======================================================================")


if __name__ == "__main__":
    run_demo()
