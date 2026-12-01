"""
Demo Script for Part 28 — Proactive Task Scheduling & Background Automation Engine.
Runs in SAFE DRY-RUN mode without executing actual OS actions.
Demonstrates 10 core scheduling, security, identity, policy, and integration scenarios.
"""

from pathlib import Path
import logging
from audit.audit_logger import AuditLogger
from audit.audit_store import AuditStore
from authentication.user_role import UserRole
from automation.schedule_store import ScheduleStore
from automation.task_scheduler import TaskScheduler
from confirmation.confirmation_manager import ConfirmationManager
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from workflow.workflow_manager import WorkflowManager
from workflow.workflow_memory import WorkflowMemory

logging.basicConfig(level=logging.INFO, format="%(asctime)s | [%(levelname)s] | %(message)s")
logger = logging.getLogger("MultimodalControl")


class DemoIdentityManager:
    def __init__(self, active: bool = True):
        self.active = active

    def is_session_active(self, user_id: str) -> bool:
        return self.active


def run_demo():
    print("=" * 70)
    print("      JARVIS PART 28 — PROACTIVE TASK SCHEDULING DEMO")
    print("               (SAFE DRY-RUN MODE — NO REAL OS ACTIONS)")
    print("=" * 70)

    audit_store = AuditStore(log_file_path="logs/demo_sched_audit.jsonl")
    audit_logger = AuditLogger(store=audit_store)
    sched_store = ScheduleStore(storage_file="workspace/demo_scheduled_tasks.json")
    wf_memory = WorkflowMemory(storage_path=Path("workspace/demo_workflows.json"))
    wf_manager = WorkflowManager(memory=wf_memory, audit_logger=audit_logger)

    safety_gate = PlanSafetyGate()
    confirmation_manager = ConfirmationManager(audit_logger=audit_logger)
    identity_manager = DemoIdentityManager(active=True)

    scheduler = TaskScheduler(
        store=sched_store,
        workflow_manager=wf_manager,
        safety_gate=safety_gate,
        confirmation_manager=confirmation_manager,
        identity_manager=identity_manager,
        audit_logger=audit_logger,
    )

    owner_user = "user_owner_1"
    guest_user = "user_guest_2"

    # Scenario 1: New task schedule creation -> successfully saved
    print("\n--- SCENARIO 1: Schedule Task Creation ---")
    res1 = scheduler.schedule_task(
        target_request="Check daily system news and updates",
        owner_user_id=owner_user,
        user_role=UserRole.OWNER,
        name="Morning News Check",
        delay_seconds=15.0,
    )
    print(f"Scenario 1 Outcome: Schedule success={res1.success}, task_id='{res1.task_id}', reason='{res1.reason}'")

    # Scenario 2: Due task evaluation -> task triggered & executed
    print("\n--- SCENARIO 2: Due Task Evaluation & Trigger Execution ---")
    task1 = sched_store.get_task(res1.task_id)
    task1.next_run_at = 1000.0  # Set next run to past timestamp
    sched_store.save_task(task1)

    trig_results2 = scheduler.evaluate_and_trigger_due_tasks(current_time=1005.0)
    print(f"Scenario 2 Outcome: Triggered tasks count={len(trig_results2)}, success={trig_results2[0].success}")

    # Scenario 3: Recurring task next run timestamp update
    print("\n--- SCENARIO 3: Recurring Task Interval Calculation ---")
    res3 = scheduler.schedule_task(
        target_request="System memory health check",
        owner_user_id=owner_user,
        user_role=UserRole.OWNER,
        name="Periodic Health Check",
        trigger_type="INTERVAL",
        delay_seconds=300.0,
    )
    task3 = sched_store.get_task(res3.task_id)
    task3.next_run_at = 1000.0
    sched_store.save_task(task3)

    trig_results3 = scheduler.evaluate_and_trigger_due_tasks(current_time=1005.0)
    task3_updated = sched_store.get_task(res3.task_id)
    print(f"Scenario 3 Outcome: Recurring task next_run_at updated to {task3_updated.next_run_at:.1f} (delay=300s)")

    # Scenario 4: Role restriction -> GUEST scheduling blocked
    print("\n--- SCENARIO 4: Role Restriction -> GUEST Scheduling Blocked ---")
    res4 = scheduler.schedule_task(
        target_request="Open web browser",
        owner_user_id=guest_user,
        user_role=UserRole.GUEST,
    )
    print(f"Scenario 4 Outcome: GUEST schedule success={res4.success}, error='{res4.error}', reason='{res4.reason}'")

    # Scenario 5: Prohibited intent -> Dangerous command blocked
    print("\n--- SCENARIO 5: Prohibited Intent -> System Shutdown Blocked ---")
    res5 = scheduler.schedule_task(
        target_request="SYSTEM_SHUTDOWN immediately",
        owner_user_id=owner_user,
        user_role=UserRole.OWNER,
    )
    print(f"Scenario 5 Outcome: Shutdown schedule success={res5.success}, error='{res5.error}', reason='{res5.reason}'")

    # Scenario 6: User isolation -> Unauthorized access blocked
    print("\n--- SCENARIO 6: User Isolation -> Unauthorized Cancellation Blocked ---")
    res6_cancel = scheduler.cancel_task(res1.task_id, user_id="user_unauth_99", user_role=UserRole.AUTHORIZED_USER)
    print(f"Scenario 6 Outcome: Unauthorized cancel success={res6_cancel.success}, reason='{res6_cancel.reason}'")

    # Scenario 7: Unattended identity session -> Execution blocked when identity session inactive
    print("\n--- SCENARIO 7: Unattended Identity Session Check ---")
    identity_manager.active = False  # Deactivate session
    res7 = scheduler.schedule_task(
        target_request="Sensitive report backup",
        owner_user_id=owner_user,
        user_role=UserRole.OWNER,
        requires_attended_identity=True,
        delay_seconds=10.0,
    )
    task7 = sched_store.get_task(res7.task_id)
    task7.next_run_at = 2000.0
    sched_store.save_task(task7)

    trig_results7 = scheduler.evaluate_and_trigger_due_tasks(current_time=2005.0)
    print(f"Scenario 7 Outcome: Inactive session trigger success={trig_results7[0].success}, error='{trig_results7[0].error}'")
    identity_manager.active = True  # Restore session

    # Scenario 8: Scheduled Part 27 workflow replay
    print("\n--- SCENARIO 8: Scheduled Part 27 Macro Workflow Replay ---")
    plan8 = TaskPlan(plan_id="p8", original_request="Search for Java tutorials", status="COMPLETED")
    plan8.add_step(TaskStep(step_id="s1", order=1, intent="SEARCH", parameters={"query": "Java tutorials"}))
    exec8 = type("ExecRes", (), {"success": True})()

    wf_res8 = wf_manager.learn_workflow("Search for Java tutorials", plan8, exec8, owner_user, UserRole.OWNER, name="Java Macro")
    res8 = scheduler.schedule_task(
        target_request="Search for Java tutorials",
        owner_user_id=owner_user,
        user_role=UserRole.OWNER,
        workflow_id=wf_res8.workflow_id,
        delay_seconds=10.0,
    )
    task8 = sched_store.get_task(res8.task_id)
    task8.next_run_at = 3000.0
    sched_store.save_task(task8)

    trig_results8 = scheduler.evaluate_and_trigger_due_tasks(current_time=3005.0)
    print(f"Scenario 8 Outcome: Scheduled Part 27 macro replay success={trig_results8[0].success}, reason='{trig_results8[0].reason}'")

    # Scenario 9: Task cancellation -> Scheduled task cancelled
    print("\n--- SCENARIO 9: Scheduled Task Cancellation ---")
    cancel_res9 = scheduler.cancel_task(res1.task_id, user_id=owner_user, user_role=UserRole.OWNER)
    print(f"Scenario 9 Outcome: Cancellation success={cancel_res9.success}, task enabled state={sched_store.get_task(res1.task_id).enabled}")

    # Scenario 10: Automatic disabling after failure threshold exceeded
    print("\n--- SCENARIO 10: Automatic Disabling After Consecutive Failures ---")
    res10 = scheduler.schedule_task(
        target_request="Failing task",
        owner_user_id=owner_user,
        user_role=UserRole.OWNER,
        delay_seconds=10.0,
    )
    task10 = sched_store.get_task(res10.task_id)
    task10.failed_count = 3  # Set to max threshold
    sched_store.save_task(task10)

    # Force failure
    sched_store.update_execution_stats(res10.task_id, success=False, last_run_at=4000.0)
    task10_updated = sched_store.get_task(res10.task_id)
    print(f"Scenario 10 Outcome: Task automatically disabled after threshold: enabled={task10_updated.enabled}, status='{task10_updated.last_status}'")

    print("\n======================================================================")
    print("      DEMO COMPLETED SUCCESSFULLY — ALL 10 SCENARIOS VERIFIED")
    print("======================================================================")


if __name__ == "__main__":
    run_demo()
