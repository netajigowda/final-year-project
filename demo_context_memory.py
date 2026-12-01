"""
Demo Script for Part 14 — Context + Conversation Memory.
Demonstrates multi-turn conversation memory, symbolic reference resolution,
file/application tracking, context expiration, and clarification flagging without executing computer actions.
PURE SEMANTIC DEMONSTRATION ONLY — NO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import sys
from assistant.assistant_core import AssistantCore


def run_demo() -> None:
    """
    Executes Part 14 Context + Conversation Memory demonstration across required multi-turn scenarios.
    """
    print("=" * 80)
    print("  PART 14 - CONTEXT + CONVERSATION MEMORY DEMO")
    print("  Safe JARVIS Laptop Assistant Semantic Memory Layer")
    print("  (Pure Semantic Resolution - No OS Actions Executed)")
    print("=" * 80)

    core = AssistantCore()

    # Conversation 1
    print("\n--- Conversation 1: Application -> Search -> Result Reference ---")
    core.reset()
    
    t1 = core.parse_request("Open Chrome.", timestamp=100.0)
    resp1 = core.parser.create_response(t1)
    print(f"User     : 'Open Chrome.'")
    print(f"Assistant: '{resp1.message}'")

    t2 = core.parse_request("Search for Java tutorials.", timestamp=105.0)
    resp2 = core.parser.create_response(t2)
    print(f"User     : 'Search for Java tutorials.'")
    print(f"Assistant: '{resp2.message}'")

    t3 = core.parse_request("Open the first result.", timestamp=110.0)
    resp3 = core.parser.create_response(t3)
    print(f"User     : 'Open the first result.'")
    print(f"Assistant: '{resp3.message}'")

    sym_ctx = core.resolver.get_symbolic_context()
    print("\nDisplay:")
    print(f"  Current Application : {sym_ctx.get('CURRENT_APPLICATION', {}).get('value')}")
    print(f"  Previous Search     : {sym_ctx.get('PREVIOUS_RESULT', {}).get('value')}")
    print(f"  Target Reference    : {t3.target}")

    # Conversation 2
    print("\n--- Conversation 2: File Context & Pronoun Resolution ---")
    core.reset()

    t1_f = core.parse_request("Open project.pdf.", timestamp=100.0)
    print(f"User     : 'Open project.pdf.'")

    t2_f = core.parse_request("Rename it to final report.", timestamp=105.0)
    print(f"User     : 'Rename it to final report.'")

    print("\nDisplay:")
    print(f"  Current File        : {t2_f.resolved_reference}")
    print(f"  Reference Resolved  : {t2_f.target}")
    print(f"  New Name            : {t2_f.parameters.get('new_name')}")

    # Conversation 3
    print("\n--- Conversation 3: Missing Context / Pronoun Resolution ---")
    core.reset()

    t1_m = core.parse_request("Move it to Documents.", timestamp=100.0)
    print(f"User     : 'Move it to Documents.' (with no previous context)")

    print("\nDisplay:")
    print(f"  Clarification Required : {t1_m.requires_clarification}")
    print(f"  Resolved Reference     : {t1_m.resolved_reference}")

    print("\n" + "=" * 80)
    print("  DEMO COMPLETED SUCCESSFULLY - NO OS/COMPUTER ACTIONS WERE EXECUTED")
    print("=" * 80)


if __name__ == "__main__":
    run_demo()
