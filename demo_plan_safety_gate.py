"""
Demo script for Part 16 — JARVIS Plan Validation + Safety Gate.
Demonstrates deterministic, side-effect free safety evaluation of various TaskPlans.
IMPORTANT: THIS DEMO DOES NOT EXECUTE ANY OS ACTIONS OR OS APIS.
"""

from assistant.assistant_intent import AssistantIntent, RiskLevel
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate


def run_demo():
    gate = PlanSafetyGate()
    print("==================================================")
    print("JARVIS PLAN VALIDATION + SAFETY GATE DEMO (PART 16)")
    print("==================================================\n")

    scenarios = []

    # Scenario 1: Safe screenshot plan
    p1 = TaskPlan(plan_id="p1", original_request="take screenshot", status="READY")
    p1.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.TAKE_SCREENSHOT.value, risk_level=RiskLevel.LOW_RISK.value))
    scenarios.append(("1. Safe Screenshot Plan", p1))

    # Scenario 2: Open Chrome plan
    p2 = TaskPlan(plan_id="p2", original_request="open chrome", status="READY")
    p2.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target="Chrome", risk_level=RiskLevel.LOW_RISK.value))
    scenarios.append(("2. Open Chrome Plan", p2))

    # Scenario 3: Download + move plan
    p3 = TaskPlan(plan_id="p3", original_request="download report.pdf and move to documents", status="READY")
    p3.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="report.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
    p3.add_step(TaskStep(step_id="step_2", order=2, intent=AssistantIntent.MOVE_FILE.value, target="report.pdf", parameters={"destination": "Documents"}, dependencies=["step_1"], risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
    scenarios.append(("3. Download + Move Plan", p3))

    # Scenario 4: Shutdown plan
    p4 = TaskPlan(plan_id="p4", original_request="shutdown computer", status="READY")
    p4.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, risk_level=RiskLevel.HIGH_RISK.value))
    scenarios.append(("4. Shutdown Plan", p4))

    # Scenario 5: Invalid dependency plan
    p5 = TaskPlan(plan_id="p5", original_request="search for docs with invalid dependency", status="READY")
    p5.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.SEARCH.value, parameters={"query": "docs"}, dependencies=["step_99"]))
    scenarios.append(("5. Invalid Dependency Plan", p5))

    # Scenario 6: Missing parameter plan
    p6 = TaskPlan(plan_id="p6", original_request="open application without target", status="READY")
    p6.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target=None))
    scenarios.append(("6. Missing Parameter Plan", p6))

    # Scenario 7: Unknown intent plan
    p7 = TaskPlan(plan_id="p7", original_request="perform unknown intent", status="READY")
    p7.add_step(TaskStep(step_id="step_1", order=1, intent="DO_MAGIC"))
    scenarios.append(("7. Unknown Intent Plan", p7))

    # Scenario 8: Circular dependency plan
    p8 = TaskPlan(plan_id="p8", original_request="circular dependency step 1 and step 2", status="READY")
    p8.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, dependencies=["step_2"]))
    p8.add_step(TaskStep(step_id="step_2", order=2, intent=AssistantIntent.SCROLL_UP.value, dependencies=["step_1"]))
    scenarios.append(("8. Circular Dependency Plan", p8))

    # Scenario 9: STOP_CONTROL plan
    p9 = TaskPlan(plan_id="p9", original_request="emergency stop control", status="READY")
    p9.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.STOP_CONTROL.value))
    scenarios.append(("9. STOP_CONTROL Plan", p9))

    for title, plan in scenarios:
        res = gate.validate(plan)
        print(f"--- {title} ---")
        print(f"Original Request:       '{plan.original_request}'")
        print(f"Status:                 {res.status}")
        print(f"Valid:                  {res.is_valid}")
        print(f"Safe:                   {res.is_safe}")
        print(f"Risk:                   {res.risk_level}")
        print(f"Requires Confirmation:  {res.requires_confirmation}")
        print(f"Can Execute:            {res.can_execute}")
        print(f"Warnings:               {res.warnings}")
        print(f"Blocked Reason:         {res.blocked_reason}")
        print(f"Invalid Steps:          {res.invalid_steps}")
        print(f"Message:                {res.message}")
        print()

    print("==================================================")
    print("DEMO COMPLETED — NO OS ACTIONS EXECUTED")
    print("==================================================")


if __name__ == "__main__":
    run_demo()
