"""
BrowserResult Model for Part 21 — JARVIS Controlled Browser Automation.
Encapsulates structured execution output for browser control operations.
PURE DATA MODEL ONLY — NO DIRECT UNRESTRICTED OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class BrowserResult:
    """
    Structured outcome model returned by BrowserController.

    Attributes:
        success (bool): True if browser action succeeded.
        action (str): Action type ("OPEN", "SEARCH", "NAVIGATE", "BACK", "FORWARD", "REFRESH", "NEW_TAB", "CLOSE_TAB", "CLOSE_BROWSER").
        browser_name (str): Canonical browser display name.
        url (Optional[str]): Current active or target URL.
        query (Optional[str]): Search query text if applicable.
        message (str): Human-readable status message.
        executed (bool): True if action was executed.
        error (Optional[str]): Error code or description if failed.
        timestamp (float): Event completion timestamp.
        metadata (Dict[str, Any]): Contextual metadata dictionary.
    """

    success: bool = False
    action: str = "OPEN"
    browser_name: str = ""
    url: Optional[str] = None
    query: Optional[str] = None
    message: str = ""
    executed: bool = False
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts BrowserResult to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "action": self.action,
            "browser_name": self.browser_name,
            "url": self.url,
            "query": self.query,
            "message": self.message,
            "executed": self.executed,
            "error": self.error,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }
