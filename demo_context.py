"""
Independent manual testing script for Part 6 Context-Aware Intent Processing.
Demonstrates:
1. SEARCH("Java tutorials")
2. Context stores the search query
3. SEARCH with no query -> Previous query is preserved
4. SCROLL_DOWN -> Follow-up interaction
5. Show context state
6. Reset context -> Show cleared state
NO OS actions, browser opening, or computer control performed.
"""

from context.context_manager import ContextManager
from fusion.fusion_result import FusionResult, FusionState


def run_context_demo() -> None:
    cm = ContextManager()
    t = 100.0  # Initial timestamp in seconds

    print("\n=== CONTEXT-AWARE INTENT PROCESSING DEMO ===")

    # Step 1: SEARCH("Java tutorials")
    print("\n1. Initial Interaction: SEARCH with query 'Java tutorials'")
    fr1 = FusionResult("SEARCH", FusionState.VOICE_ONLY, confidence=1.0, query="Java tutorials")
    res1 = cm.update(fr1, timestamp=t)
    print(f" -> Result: Intent='{res1.intent}', Query='{res1.query}', Used Context={res1.used_context}")
    print(f" -> Reason: {res1.reason}")

    # Step 2: Context stores the search
    print("\n2. Stored Context State:")
    ctx2 = cm.get_context()
    print(f" -> {ctx2}")

    # Step 3 & 4: SEARCH with no query -> Previous query preserved from context
    print("\n3. Follow-up Interaction: SEARCH with NO query (query=None)")
    t += 5.0
    fr3 = FusionResult("SEARCH", FusionState.VOICE_ONLY, confidence=1.0, query=None)
    res3 = cm.update(fr3, timestamp=t)
    print(f" -> Result: Intent='{res3.intent}', Query='{res3.query}', Used Context={res3.used_context}")
    print(f" -> Reason: {res3.reason}")

    # Step 5: SCROLL_DOWN
    print("\n4. Next Interaction: Voice Command 'SCROLL_DOWN'")
    t += 5.0
    fr5 = FusionResult("SCROLL_DOWN", FusionState.VOICE_ONLY, confidence=1.0)
    res5 = cm.update(fr5, timestamp=t)
    print(f" -> Result: Intent='{res5.intent}', Query='{res5.query}', Used Context={res5.used_context}")
    print(f" -> Reason: {res5.reason}")

    # Step 6: Show context state
    print("\n5. Current Stored Context State:")
    ctx6 = cm.get_context()
    print(f" -> {ctx6}")

    # Step 7 & 8: Reset context -> Show cleared state
    print("\n6. Resetting Context State...")
    cm.reset()
    ctx8 = cm.get_context()
    print(f" -> Cleared Context State: {ctx8}")


if __name__ == "__main__":
    run_context_demo()
