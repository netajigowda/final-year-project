"""
Interactive Command-Line Demonstration Script for Part 11 — JARVIS Assistant Core Foundation.
Accepts typed natural-language user requests, processes them through AssistantCore,
and outputs structured AssistantRequest models with zero OS execution.
"""

import json
import sys
from typing import List

from assistant.assistant_core import AssistantCore


def print_banner() -> None:
    """Print welcome banner for JARVIS Assistant Core Demo."""
    print("=" * 75)
    print("      JARVIS INTELLIGENT ASSISTANT CORE — DEMONSTRATION MODE")
    print("      PART 11 — NATURAL LANGUAGE COMMON REPRESENTATION LAYER")
    print("=" * 75)
    print("NOTE: Pure semantic processing mode. No computer actions will be executed.")
    print("Type your request in natural language (or 'exit' / 'quit' to stop).\n")


def display_request(request) -> None:
    """Formats and prints AssistantRequest details."""
    d = request.to_dict()
    print("-" * 65)
    print(f"  Original Input : '{request.original_text}'")
    print(f"  Normalized Text: '{request.normalized_text}'")
    print(f"  Resolved Intent: {request.intent}")
    print(f"  Target         : {request.target if request.target else 'None'}")
    print(f"  Language       : {request.language}")
    print(f"  Confidence     : {request.confidence:.2f}")
    print(f"  Risk Level     : {request.risk_level}")
    print(f"  Confirmation   : {'YES (Required)' if request.requires_confirmation else 'NO (Safe)'}")
    print(f"  Is Safe        : {request.is_safe}")
    print(f"  Context Ref    : {request.context_reference if request.context_reference else 'None'}")
    print(f"  Parameters     : {json.dumps(request.parameters)}")
    if request.is_multi_step:
        print(f"  Multi-Step     : YES ({len(request.steps_preview)} steps)")
        for step in request.steps_preview:
            print(f"    -> Step {step['step']}: {step['intent']} (Clause: '{step['clause_text']}')")
    else:
        print("  Multi-Step     : NO")
    print("-" * 65 + "\n")


def run_predefined_test_suite(core: AssistantCore) -> None:
    """Runs a batch of predefined example queries to demonstrate functionality."""
    sample_queries: List[str] = [
        "Open Chrome",
        "Search for Java internships",
        "Create a folder called Final Year Project",
        "Download this PDF",
        "Delete this file",
        "Find my resume",
        "Hey Control, can you download this?",
        "Find my project report and rename it to final report",
        "shutdown the laptop",
    ]

    print("\n" + "=" * 75)
    print("  RUNNING PREDEFINED DEMONSTRATION TEST SUITE")
    print("=" * 75 + "\n")

    for query in sample_queries:
        req = core.parse_request(query)
        display_request(req)


def main() -> None:
    """Main entry point for JARVIS Assistant Core Interactive Demo."""
    core = AssistantCore()
    print_banner()

    # If --batch flag or non-interactive pipe, run predefined test suite
    if "--batch" in sys.argv or not sys.stdin.isatty():
        run_predefined_test_suite(core)
        return

    # Interactive prompt loop
    try:
        while True:
            user_input = input("JARVIS Input > ").strip()
            if not user_input:
                continue

            if user_input.lower() in ("exit", "quit", "q"):
                print("\nExiting JARVIS Assistant Core Demo.")
                break

            if user_input.lower() in ("--test", "test", "demo"):
                run_predefined_test_suite(core)
                continue

            req = core.parse_request(user_input)
            display_request(req)

    except (KeyboardInterrupt, EOFError):
        print("\nDemo session ended.")


if __name__ == "__main__":
    main()
