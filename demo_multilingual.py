"""
Interactive Command-Line Demonstration Script for Part 12 — Multilingual JARVIS Voice Engine.
Accepts typed multilingual user requests across English, Telugu, Hindi, Kannada, Tamil,
processes them through LanguageDetector, LanguageNormalizer, AssistantCore, and outputs
structured AssistantRequest models with zero OS execution.
"""

import json
import sys
from typing import List

# Force UTF-8 output encoding for Indic Unicode characters on Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8")

from multilingual.multilingual_voice_engine import MultilingualVoiceEngine


def print_banner() -> None:
    """Print welcome banner for JARVIS Multilingual Voice Engine Demo."""
    print("=" * 75)
    print("    JARVIS MULTILINGUAL VOICE ENGINE — DEMONSTRATION MODE")
    print("    PART 12 — ENGLISH, TELUGU, HINDI, KANNADA, TAMIL RESOLUTION")
    print("=" * 75)
    print("NOTE: Pure semantic processing mode. Zero computer actions will be executed.")
    print("Supported Languages: English (en), Telugu (te), Hindi (hi), Kannada (kn), Tamil (ta)\n")


def display_multilingual_request(request) -> None:
    """Formats and prints AssistantRequest details for multilingual demo."""
    print("-" * 65)
    print(f"  Input Text     : '{request.original_text}'")
    print(f"  Normalized Text: '{request.normalized_text}'")
    print(f"  Language       : {request.language.upper()}")
    print(f"  Resolved Intent: {request.intent}")
    print(f"  Target         : {request.target if request.target else 'None'}")
    print(f"  Confidence     : {request.confidence:.2f}")
    print(f"  Risk Level     : {request.risk_level}")
    print(f"  Confirmation   : {'YES (Required)' if request.requires_confirmation else 'NO (Safe)'}")
    print(f"  Parameters     : {request.parameters}")
    print("-" * 65 + "\n")


def run_predefined_multilingual_suite(engine: MultilingualVoiceEngine) -> None:
    """Runs a batch of predefined multilingual queries to demonstrate resolution."""
    sample_queries: List[str] = [
        "దీన్ని డౌన్లోడ్ చేయి",                     # Telugu: Download this
        "इसे डाउनलोड करो",                        # Hindi: Download this
        "ಇದನ್ನು ಡೌನ್ಲೋಡ್ ಮಾಡು",                    # Kannada: Download this
        "இதை டவுன்லோட் செய்",                    # Tamil: Download this
        "Download this",                         # English: Download this
        "ఈ file download చేయి",                  # Tang-Telugu: Mixed download
        "జావా ఇంటర్న్షిప్ల కోసం వెతుకు",           # Telugu: Search
        "नीचे स्क्रॉल करो",                       # Hindi: Scroll down
        "ஸ்கிரீன்ஷாட் எடு",                        # Tamil: Screenshot
    ]

    print("\n" + "=" * 75)
    print("  RUNNING MULTILINGUAL DEMONSTRATION TEST SUITE")
    print("=" * 75 + "\n")

    for query in sample_queries:
        req = engine.process_text(query)
        display_multilingual_request(req)


def main() -> None:
    """Main entry point for JARVIS Multilingual Voice Engine Interactive Demo."""
    engine = MultilingualVoiceEngine()
    print_banner()

    # If --batch flag or non-interactive pipe, run predefined test suite
    if "--batch" in sys.argv or not sys.stdin.isatty():
        run_predefined_multilingual_suite(engine)
        return

    # Interactive prompt loop
    try:
        while True:
            user_input = input("Multilingual Input > ").strip()
            if not user_input:
                continue

            if user_input.lower() in ("exit", "quit", "q"):
                print("\nExiting Multilingual Voice Engine Demo.")
                break

            if user_input.lower() in ("--test", "test", "demo"):
                run_predefined_multilingual_suite(engine)
                continue

            req = engine.process_text(user_input)
            display_multilingual_request(req)

    except (KeyboardInterrupt, EOFError):
        print("\nDemo session ended.")


if __name__ == "__main__":
    main()
