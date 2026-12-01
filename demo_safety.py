"""
Demo script for Part 7 — Intent Validation & Command Safety.
Demonstrates deterministic validation of multimodal context intents without OS actions.
"""

from context.context_manager import ContextIntentResult
from safety.intent_validator import IntentValidator


def main() -> None:
    """
    Demonstrate Part 7 Intent Validation across 7 key scenarios.
    """
    print("=" * 70)
    print("PART 7 — INTENT VALIDATION & COMMAND SAFETY DEMO")
    print("=" * 70)

    validator = IntentValidator()

    scenarios = [
        ("1. LEFT_CLICK with confidence 0.90", ContextIntentResult("LEFT_CLICK", confidence=0.90)),
        ("2. LEFT_CLICK with confidence 0.40", ContextIntentResult("LEFT_CLICK", confidence=0.40)),
        ("3. SEARCH with 'Java tutorials'", ContextIntentResult("SEARCH", query="Java tutorials", confidence=0.90)),
        ("4. SEARCH without query", ContextIntentResult("SEARCH", query=None, confidence=0.90)),
        (
            "5. CONFLICT",
            ContextIntentResult("UNKNOWN", confidence=0.0, reason="Multimodal conflict between gesture and voice"),
        ),
        ("6. STOP_CONTROL", ContextIntentResult("STOP_CONTROL", confidence=0.50)),
        ("7. UNKNOWN", ContextIntentResult("UNKNOWN", confidence=0.90)),
    ]

    for label, input_ctx in scenarios:
        result = validator.validate(input_ctx)
        print(f"\nScenario: {label}")
        print(f"  Input Intent  : {input_ctx.intent}")
        print(f"  Input Query   : {input_ctx.query}")
        print(f"  Confidence    : {input_ctx.confidence:.2f}")
        print(f"  Validation    : {result.validation_state.value}")
        print(f"  Is Valid?     : {result.is_valid}")
        print(f"  Is Safe?      : {result.is_safe}")
        print(f"  Requires Conf?: {result.requires_confirmation}")
        print(f"  Reason        : {result.reason}")

    print("\n" + "=" * 70)
    print("DEMO COMPLETE — ZERO OS ACTIONS EXECUTED")
    print("=" * 70)


if __name__ == "__main__":
    main()
