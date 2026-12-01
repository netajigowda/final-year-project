"""
AuditQuery Engine for Part 24 — Security Audit Logging & Event Monitoring.
Provides controlled, read-only filtering and tamper integrity checking over stored AuditEvents.
PURE QUERY ENGINE ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
from typing import Any, Dict, List, Optional, Union

from audit.audit_event import AuditEvent
from audit.audit_event_type import AuditEventType
from audit.audit_result import AuditIntegrityResult, AuditQueryResult
from audit.audit_severity import AuditSeverity
from audit.audit_store import AuditStore

logger = logging.getLogger("MultimodalControl")


class AuditQuery:
    """
    Read-only audit query engine for inspecting security logs and verifying hash chain integrity.
    """

    def __init__(self, store: AuditStore):
        self.store: AuditStore = store

    def query_events(
        self,
        user_id: Optional[str] = None,
        event_type: Optional[Union[AuditEventType, str]] = None,
        severity: Optional[Union[AuditSeverity, str]] = None,
        task_id: Optional[str] = None,
        plan_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        success_only: Optional[bool] = None,
        limit: Optional[int] = None,
    ) -> AuditQueryResult:
        """
        Executes read-only query over audit events with flexible filtering parameters.
        """
        try:
            all_events = self.store.read_all_events()
            filtered: List[AuditEvent] = []

            ev_type_str = str(event_type.value if isinstance(event_type, AuditEventType) else event_type).upper() if event_type else None
            sev_str = str(severity.value if isinstance(severity, AuditSeverity) else severity).upper() if severity else None

            for evt in all_events:
                if user_id and evt.user_id != user_id:
                    continue
                if ev_type_str and evt.event_type != ev_type_str:
                    continue
                if sev_str and evt.severity != sev_str:
                    continue
                if task_id and evt.task_id != task_id:
                    continue
                if plan_id and evt.plan_id != plan_id:
                    continue
                if correlation_id and evt.correlation_id != correlation_id:
                    continue
                if start_time and evt.timestamp < start_time:
                    continue
                if end_time and evt.timestamp > end_time:
                    continue
                if success_only is not None and evt.success != success_only:
                    continue

                filtered.append(evt)

            # Sort chronological
            filtered.sort(key=lambda e: e.timestamp)

            if limit and limit > 0:
                filtered = filtered[-limit:]

            query_params = {
                "user_id": user_id,
                "event_type": ev_type_str,
                "severity": sev_str,
                "task_id": task_id,
                "plan_id": plan_id,
                "correlation_id": correlation_id,
                "start_time": start_time,
                "end_time": end_time,
                "limit": limit,
            }

            return AuditQueryResult(
                success=True,
                total_events=len(all_events),
                returned_events=len(filtered),
                events=filtered,
                query_params=query_params,
                message=f"Query returned {len(filtered)} matching audit events.",
            )
        except Exception as e:
            logger.error(f"AuditQuery error during query execution: {e}")
            return AuditQueryResult(
                success=False,
                total_events=0,
                returned_events=0,
                events=[],
                message="Audit query failed.",
                error=str(e),
            )

    def query_recent_security_events(self, limit: int = 50) -> AuditQueryResult:
        """
        Queries recent HIGH and CRITICAL severity events or security policy violations.
        """
        all_events = self.store.read_all_events()
        security_events = [
            e for e in all_events
            if e.severity in ("HIGH", "CRITICAL")
            or not e.success
            or "SECURITY" in e.event_type
            or "DENIED" in e.event_type
            or "BLOCKED" in e.event_type
            or "REJECTED" in e.event_type
        ]
        security_events.sort(key=lambda e: e.timestamp)
        if limit > 0:
            security_events = security_events[-limit:]

        return AuditQueryResult(
            success=True,
            total_events=len(all_events),
            returned_events=len(security_events),
            events=security_events,
            query_params={"security_only": True, "limit": limit},
            message=f"Retrieved {len(security_events)} security audit events.",
        )

    def verify_integrity(self) -> AuditIntegrityResult:
        """
        Verifies SHA-256 chain integrity across all stored audit records.
        """
        try:
            is_valid, total, tampered_id = self.store.verify_chain_integrity()
            if is_valid:
                return AuditIntegrityResult(
                    is_valid=True,
                    total_events=total,
                    message=f"Audit chain integrity VERIFIED across {total} events.",
                )
            else:
                return AuditIntegrityResult(
                    is_valid=False,
                    total_events=total,
                    tampered_event_id=tampered_id,
                    message=f"Audit chain TAMPERING DETECTED at event '{tampered_id}'.",
                    error="TAMPERING_DETECTED",
                )
        except Exception as e:
            logger.error(f"AuditQuery error during integrity check: {e}")
            return AuditIntegrityResult(
                is_valid=False,
                total_events=0,
                message="Integrity check failed due to exception.",
                error=str(e),
            )
