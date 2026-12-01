"""
Demo Script for Part 13 — Natural Language Intent Understanding.
Demonstrates rule-based NLU, parameter extraction, target resolution, risk classification,
multi-step detection, context references, and response generation without executing computer actions.
PURE SEMANTIC DEMONSTRATION ONLY — NO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import sys
from typing import List
from assistant.natural_language_parser import NaturalLanguageParser


def run_demo() -> None:
    """
    Executes Part 13 Natural Language Intent Understanding demonstration across required test cases.
    """
    print("=" * 80)
    print("  PART 13 - NATURAL LANGUAGE INTENT UNDERSTANDING DEMO")
    print("  Safe JARVIS Laptop Assistant Semantic Understanding Layer")
    print("  (Pure Semantic Processing - No OS Actions Executed)")
    print("=" * 80)

    parser = NaturalLanguageParser()

    demo_cases: List[str] = [
        "please download this file",
        "open chrome",
        "search for java tutorials",
        "create a folder called projects",
        "rename this to project report",
        "move this to documents",
        "take a screenshot",
        "open chrome and search for java",
        "hey control",
        "do something interesting",
    ]

    for idx, text in enumerate(demo_cases, start=1):
        print(f"\n--- Case {idx}: '{text}' ---")
        request = parser.parse(text)
        response = parser.create_response(request)

        print(f"Original Text          : {request.original_text}")
        print(f"Normalized Text        : {request.normalized_text}")
        print(f"Detected Intent        : {request.intent}")
        print(f"Target                 : {request.target}")
        print(f"Parameters             : {request.parameters}")
        print(f"Confidence             : {request.confidence:.2f}")
        print(f"Risk Level             : {request.risk_level}")
        print(f"Requires Confirmation  : {request.requires_confirmation}")
        print(f"Is Safe                : {request.is_safe}")
        print(f"Multi-step Status      : {request.is_multi_step}")
        if request.is_multi_step:
            print(f"     |- Steps Count    : {len(request.steps_preview)}")
            for step in request.steps_preview:
                print(f"        * Step {step['step']}: intent={step['intent']}, clause='{step['clause_text']}'")
        print(f"Clarification Status   : {request.requires_clarification}")
        print(f"Assistant Feedback     : success={response.success} | message='{response.message}'")

    print("\n" + "=" * 80)
    print("  DEMO COMPLETED SUCCESSFULLY — NO OS/COMPUTER ACTIONS WERE EXECUTED")
    print("=" * 80)


if __name__ == "__main__":
    run_demo()
