"""
Demo script for Part 19 — JARVIS Task Execution Engine.
Demonstrates step-by-step plan execution, verification, short-circuit failure handling,
confirmation gating, and emergency stop using safe ActionExecutor mocking.
IMPORTANT: THIS DEMO DOES NOT EXECUTE ANY OS ACTIONS OR OS APIS.
"""

from unittest.mock import MagicMock
from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from execution.execution_state import ExecutionState
from execution.task_executor import TaskExecutor
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep


def run_demo():
    print("==================================================")
    print("JARVIS TASK EXECUTION ENGINE DEMO (PART 19)")
    print("==================================================\n")

    mock_action_executor = MagicMock(spec=ActionExecutor)
    conf_mgr = ConfirmationManager(timeout_seconds=30.0)

    executor = TaskExecutor(
        action_executor=mock_action_executor,
        confirmation_manager=conf_mgr,
    )

    owner = User(user_id="user_001", display_name="Project Owner", role=UserRole.OWNER)

    # Helper mock action behavior
    def mock_action_side_effect(val_res):
        intent = getattr(val_res, "intent", "UNKNOWN")
        if intent in ("SCROLL_DOWN", "SCROLL_UP", "LEFT_CLICK", "RIGHT_CLICK", "CLICK", "DOUBLE_CLICK", "COPY", "PASTE", "STOP_CONTROL"):
            return ActionResult(success=True, action=intent, executed=True, message=f"Executed {intent}")
        return ActionResult(
            success=False,
            action=intent,
            executed=False,
            message=f"Action '{intent}' is planned but not supported by ActionExecutor."
        )

    mock_action_executor.execute.side_effect = mock_action_side_effect

    # DEMO 1: Single supported action
    print("--- DEMO 1: Single Supported Action ('scroll down') ---")
    p1 = TaskPlan(plan_id="p1", original_request="scroll down", status="READY")
    p1.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, risk_level=RiskLevel.SAFE.value))
    res1 = executor.execute_plan(p1, owner)
    print(f"Request:               '{p1.original_request}'")
    print(f"Execution State:       {res1.state} | Success: {res1.success}")
    print(f"Completed Steps:       {res1.completed_steps}/{res1.total_steps}")
    print(f"Message:               {res1.message}\n")

    # DEMO 2: Multi-step supported plan
    print("--- DEMO 2: Multi-Step Supported Plan ('scroll down and left click') ---")
    p2 = TaskPlan(plan_id="p2", original_request="scroll down and left click", status="READY")
    p2.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, risk_level=RiskLevel.SAFE.value))
    p2.add_step(TaskStep(step_id="s2", order=2, intent=AssistantIntent.CLICK.value, dependencies=["s1"], risk_level=RiskLevel.SAFE.value))

    res2 = executor.execute_plan(p2, owner)
    print(f"Request:               '{p2.original_request}'")
    print(f"Execution State:       {res2.state} | Success: {res2.success}")
    print(f"Completed Steps:       {res2.completed_steps}/{res2.total_steps}\n")

    # DEMO 3: Unsupported action (Controlled failure)
    print("--- DEMO 3: Unsupported Action ('open Chrome and search for Java tutorials') ---")
    p3 = TaskPlan(plan_id="p3", original_request="open Chrome and search for Java tutorials", status="READY")
    p3.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target="Chrome"))
    p3.add_step(TaskStep(step_id="s2", order=2, intent=AssistantIntent.SEARCH.value, parameters={"query": "Java tutorials"}, dependencies=["s1"]))
    res3 = executor.execute_plan(p3, owner)
    print(f"Request:               '{p3.original_request}'")
    print(f"Execution State:       {res3.state} | Success: {res3.success}")
    print(f"Completed Steps:       {res3.completed_steps}/{res3.total_steps}")
    print(f"Failed Step ID:        {res3.failed_step_id}")
    if res3.get_failed_step():
        print(f"Error Detail:          {res3.get_failed_step().error}\n")

    # DEMO 4: Confirmation Required
    print("--- DEMO 4: Confirmation Required ('download this file') ---")
    p4 = TaskPlan(plan_id="p4", original_request="download this file", status="READY")
    p4.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="report.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))

    # 4a: Without confirmation approval
    res4_unconf = executor.execute_plan(p4, owner)
    print(f"Without Approval:      State={res4_unconf.state} | Success={res4_unconf.success}")

    # 4b: With confirmation approval
    req4, _ = conf_mgr.request_confirmation(p4, owner)
    conf_mgr.approve_confirmation(req4.confirmation_id, owner.user_id, p4)
    res4_conf = executor.execute_plan(p4, owner, confirmation_id=req4.confirmation_id)
    print(f"With Approval:         State={res4_conf.state} | Success={res4_conf.success} ({res4_conf.message})\n")

    # DEMO 5: Step Failure Short-Circuiting
    print("--- DEMO 5: Step Failure Short-Circuiting ---")
    p5 = TaskPlan(plan_id="p5", original_request="scroll down then search", status="READY")
    p5.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
    p5.add_step(TaskStep(step_id="s2", order=2, intent=AssistantIntent.SEARCH.value, parameters={"query": "java"}, dependencies=["s1"]))
    res5 = executor.execute_plan(p5, owner)

    res5 = executor.execute_plan(p5, owner)
    print(f"Step 1 State:          {res5.step_results[0].state} ({res5.step_results[0].intent})")
    print(f"Step 2 State:          {res5.step_results[1].state} ({res5.step_results[1].intent})")
    print(f"Overall Plan State:    {res5.state} (Completed {res5.completed_steps}/{res5.total_steps})\n")

    # DEMO 6: Emergency Stop Mid-Execution
    print("--- DEMO 6: Emergency Stop ---")
    p6 = TaskPlan(plan_id="p6", original_request="scroll down", status="READY")
    p6.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))

    executor.emergency_stop()
    res6 = executor.execute_plan(p6, owner)
    print(f"Emergency Stop State:  {res6.state} | Success: {res6.success}\n")

    print("==================================================")
    print("DEMO COMPLETED — NO OS ACTIONS EXECUTED")
    print("==================================================")


if __name__ == "__main__":
    run_demo()
