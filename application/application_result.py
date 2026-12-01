"""
ApplicationResult Model for Part 20 — JARVIS Application Control.
Encapsulates structured execution output for application OPEN/CLOSE operations.
PURE DATA MODEL ONLY — NO DIRECT UNRESTRICTED OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ApplicationResult:
    """
    Structured outcome model returned by ApplicationController.

    Attributes:
        success (bool): True if application operation succeeded.
        action (str): Action type ("OPEN" or "CLOSE").
        application_name (str): Canonical application name.
        message (str): Human-readable status message.
        executed (bool): True if OS action was triggered.
        error (Optional[str]): Error description if operation failed.
        timestamp (float): Event completion timestamp.
        metadata (Dict[str, Any]): Contextual metadata dictionary.
    """

    success: bool = False
    action: str = "OPEN"
    application_name: str = ""
    message: str = ""
    executed: bool = False
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts ApplicationResult to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "action": self.action,
            "application_name": self.application_name,
            "message": self.message,
            "executed": self.executed,
            "error": self.error,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }
