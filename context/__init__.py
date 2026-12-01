"""
Context package for Intelligent Multimodal Computer Control.
"""
from context.context_state import ContextState
from context.context_manager import ContextManager, ContextIntentResult

__all__ = [
    "ContextState",
    "ContextManager",
    "ContextIntentResult",
]
