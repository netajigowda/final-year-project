"""
Demo Script for Part 15 — JARVIS Task Planner.
Demonstrates deterministic task plan generation across required single-step, multi-step,
confirmation-required, context-missing, high-risk, and multilingual inputs without executing computer actions.
PURE SEMANTIC DEMONSTRATION ONLY — NO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from typing import List, Tuple
from assistant.assistant_core import AssistantCore
from planner.task_planner import TaskPlanner


def run_demo() -> None:
    """
    Executes Part 15 Task Planner demonstration across required test cases.
    """
    print("=" * 80)
    print("  PART 15 - JARVIS TASK PLANNER DEMO")
    print("  Safe JARVIS Laptop Assistant Task Planning Layer")
    print("  (Pure Semantic Planning - No OS Actions Executed)")
    print("=" * 80)

    core = AssistantCore()
    planner = TaskPlanner()

    demo_cases: List[Tuple[str, str, Optional[str]]] = [
        ("1. Open Chrome", "Open Chrome", None),
        ("2. Open Chrome and search for Java Spring Boot tutorials", "Open Chrome and search for Java Spring Boot tutorials", None),
        ("3. Download this file and move it to Documents", "Download this file and move it to Documents", None),
        ("4. Rename it to final report (without context)", "Rename it to final report", None),
        ("5. Shutdown my laptop", "Shutdown my laptop", None),
        ("6. Take a screenshot", "Take a screenshot", None),
        ("7. Multilingual request (Telugu -> 'download this')", "download this", "te"),
    ]

    for title, text, lang in demo_cases:
        print(f"\n--- Scenario: {title} ---")
        if title.startswith("4."):
            core.reset()  # Reset context so scenario 4 has no context

        req = core.parse_request(text, language=lang or "en", timestamp=100.0)
        res = planner.create_plan(req)

        print(f"Original Request       : '{req.original_text}'")
        print(f"Planning Success       : {res.success}")
        if res.requires_clarification:
            print(f"Clarification Required : True ({res.message})")

        if res.plan:
            plan = res.plan
            print(f"Plan ID                : {plan.plan_id}")
            print(f"Plan Status            : {plan.status}")
            print(f"Overall Risk           : {plan.overall_risk_level}")
            print(f"Requires Confirmation  : {plan.requires_confirmation}")
            print(f"Number of Steps        : {plan.step_count()}")
            print(f"Plan Explanation       : {plan.explanation}")

            for step in plan.steps:
                print(f"\n  [Step {step.order}]")
                print(f"    Intent               : {step.intent}")
                print(f"    Target               : {step.target}")
                print(f"    Parameters           : {step.parameters}")
                print(f"    Dependencies         : {step.dependencies}")
                print(f"    Step Risk            : {step.risk_level}")
                print(f"    Step Confirmation    : {step.requires_confirmation}")
                print(f"    Step Status          : {step.status}")
                print(f"    Step Explanation     : {step.explanation}")

    print("\n" + "=" * 80)
    print("  DEMO COMPLETED SUCCESSFULLY - NO OS/COMPUTER ACTIONS WERE EXECUTED")
    print("=" * 80)


if __name__ == "__main__":
    run_demo()
