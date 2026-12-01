"""
FileResult Model for Part 22 — JARVIS Controlled File, Folder & Download Automation.
Encapsulates structured execution output for file and download operations.
PURE DATA MODEL ONLY — NO DIRECT UNRESTRICTED OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class FileResult:
    """
    Structured outcome model returned by FileController and FileVerifier.

    Attributes:
        success (bool): True if operation succeeded.
        operation (str): Operation type ("CREATE_FOLDER", "DOWNLOAD", etc.).
        message (str): Human-readable status message.
        source (Optional[str]): Source path/URL.
        destination (Optional[str]): Destination path/folder.
        path (Optional[str]): Resulting file or folder path.
        executed (bool): True if action was executed.
        verified (bool): True if post-execution verification passed.
        error (Optional[str]): Error code or description if failed.
        timestamp (float): Event completion timestamp.
        metadata (Dict[str, Any]): Contextual metadata dictionary.
    """

    success: bool = False
    operation: str = ""
    message: str = ""
    source: Optional[str] = None
    destination: Optional[str] = None
    path: Optional[str] = None
    executed: bool = False
    verified: bool = False
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts FileResult to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "operation": self.operation,
            "message": self.message,
            "source": self.source,
            "destination": self.destination,
            "path": self.path,
            "executed": self.executed,
            "verified": self.verified,
            "error": self.error,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }
