"""
AuditEvent Data Model for Part 24 — Security Audit Logging & Event Monitoring.
Defines immutable, tamper-evident structured audit event records.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from audit.audit_event_type import AuditEventType
from audit.audit_severity import AuditSeverity


@dataclass
class AuditEvent:
    """
    Structured, tamper-evident record representing a security-relevant event.
    Contains cryptographic hash chaining (SHA-256) to detect unauthorized modification.
    """
    event_id: str = field(default_factory=lambda: f"evt_{uuid.uuid4().hex[:12]}")
    timestamp: float = field(default_factory=time.time)
    event_type: str = AuditEventType.AUTHENTICATION_SUCCESS.value
    severity: str = AuditSeverity.INFO.value
    user_id: Optional[str] = None
    user_role: str = "UNKNOWN"
    intent: Optional[str] = None
    task_id: Optional[str] = None
    plan_id: Optional[str] = None
    action_name: Optional[str] = None
    controller: Optional[str] = None
    success: bool = True
    message: str = ""
    correlation_id: Optional[str] = None
    prev_hash: str = "GENESIS"
    hash: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.hash:
            self.hash = self.compute_hash(self.prev_hash)

    def compute_hash(self, prev_hash_val: str) -> str:
        """
        Computes SHA-256 hash of deterministic event payload chained with previous event hash.
        """
        payload = {
            "event_id": str(self.event_id),
            "timestamp": round(float(self.timestamp), 4),
            "event_type": str(self.event_type),
            "severity": str(self.severity),
            "user_id": str(self.user_id) if self.user_id else None,
            "user_role": str(self.user_role),
            "intent": str(self.intent) if self.intent else None,
            "task_id": str(self.task_id) if self.task_id else None,
            "plan_id": str(self.plan_id) if self.plan_id else None,
            "action_name": str(self.action_name) if self.action_name else None,
            "controller": str(self.controller) if self.controller else None,
            "success": bool(self.success),
            "message": str(self.message),
            "correlation_id": str(self.correlation_id) if self.correlation_id else None,
            "prev_hash": str(prev_hash_val),
            "metadata": dict(sorted(self.metadata.items())) if self.metadata else {},
        }
        serialized = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def verify_integrity(self, prev_hash_val: str) -> bool:
        """
        Verifies whether event hash matches payload and previous hash chain value.
        """
        expected_hash = self.compute_hash(prev_hash_val)
        return self.hash == expected_hash

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes AuditEvent into clean JSON-serializable dictionary.
        """
        return {
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "event_type": str(self.event_type),
            "severity": str(self.severity),
            "user_id": self.user_id,
            "user_role": str(self.user_role),
            "intent": self.intent,
            "task_id": self.task_id,
            "plan_id": self.plan_id,
            "action_name": self.action_name,
            "controller": self.controller,
            "success": self.success,
            "message": self.message,
            "correlation_id": self.correlation_id,
            "prev_hash": self.prev_hash,
            "hash": self.hash,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEvent":
        """
        Deserializes AuditEvent from dictionary.
        """
        return cls(
            event_id=data.get("event_id", f"evt_{uuid.uuid4().hex[:12]}"),
            timestamp=data.get("timestamp", time.time()),
            event_type=data.get("event_type", AuditEventType.AUTHENTICATION_SUCCESS.value),
            severity=data.get("severity", AuditSeverity.INFO.value),
            user_id=data.get("user_id"),
            user_role=data.get("user_role", "UNKNOWN"),
            intent=data.get("intent"),
            task_id=data.get("task_id"),
            plan_id=data.get("plan_id"),
            action_name=data.get("action_name"),
            controller=data.get("controller"),
            success=bool(data.get("success", True)),
            message=data.get("message", ""),
            correlation_id=data.get("correlation_id"),
            prev_hash=data.get("prev_hash", "GENESIS"),
            hash=data.get("hash", ""),
            metadata=data.get("metadata", {}),
        )
