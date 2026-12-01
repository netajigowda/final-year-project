"""
Action result data model for Part 8 — Safe Computer Action Execution.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ActionResult:
    """
    Structured execution result indicating whether an action was executed, blocked, or failed.
    """
    success: bool
    action: str
    message: str
    executed: bool
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """
        Return a dictionary representation of the ActionResult.
        """
        return {
            "success": self.success,
            "action": self.action,
            "message": self.message,
            "executed": self.executed,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }
