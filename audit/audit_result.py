"""
AuditResult Data Models for Part 24 — Security Audit Logging & Event Monitoring.
Defines structured outcome containers for audit logging, queries, and chain integrity checks.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from audit.audit_event import AuditEvent


@dataclass
class AuditLogResult:
    """
    Structured outcome returned by AuditLogger.log_event().
    """
    success: bool
    event_id: Optional[str] = None
    event_type: str = ""
    severity: str = "INFO"
    hash: str = ""
    message: str = ""
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)


@dataclass
class AuditQueryResult:
    """
    Structured outcome returned by AuditQuery.
    """
    success: bool
    total_events: int = 0
    returned_events: int = 0
    events: List[AuditEvent] = field(default_factory=list)
    query_params: Dict[str, Any] = field(default_factory=dict)
    message: str = ""
    error: Optional[str] = None


@dataclass
class AuditIntegrityResult:
    """
    Structured outcome returned by audit chain verification checks.
    """
    is_valid: bool
    total_events: int = 0
    tampered_event_id: Optional[str] = None
    message: str = ""
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
