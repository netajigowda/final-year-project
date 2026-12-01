"""
ConfirmationRequest model and SHA-256 Plan Fingerprinting for Part 18 — User Confirmation Manager.
Encapsulates explicit confirmation requests bound to specific users and plan fingerprints.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from assistant.assistant_intent import AssistantIntent
from confirmation.confirmation_state import ConfirmationState
from planner.task_plan import TaskPlan


def calculate_plan_fingerprint(plan: TaskPlan) -> str:
    """
    Calculates a deterministic SHA-256 fingerprint for a TaskPlan.
    If the plan steps, targets, parameters, or order change, the fingerprint changes.
    """
    if not plan:
        return hashlib.sha256(b"EMPTY_PLAN").hexdigest()

    steps_payload = []
    for step in plan.steps:
        intent_val = step.intent.value if isinstance(step.intent, AssistantIntent) else str(step.intent)
        risk_val = step.risk_level.value if hasattr(step.risk_level, 'value') else str(step.risk_level)

        params_clean = {}
        if step.parameters:
            for k, v in sorted(step.parameters.items()):
                params_clean[str(k)] = str(v)

        steps_payload.append({
            "step_id": str(step.step_id),
            "order": int(step.order),
            "intent": str(intent_val).upper(),
            "target": str(step.target or ""),
            "parameters": params_clean,
            "dependencies": sorted([str(d) for d in step.dependencies]),
            "risk_level": str(risk_val).upper(),
        })

    payload = {
        "plan_id": str(plan.plan_id),
        "original_request": str(plan.original_request or ""),
        "steps": steps_payload,
    }

    raw_json = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(raw_json.encode("utf-8")).hexdigest()


@dataclass
class ConfirmationRequest:
    """
    Data model representing a pending or processed user confirmation request.

    Attributes:
        confirmation_id (str): Unique request identifier.
        plan_id (str): Associated TaskPlan ID.
        plan_fingerprint (str): SHA-256 fingerprint of the TaskPlan at request time.
        user_id (str): ID of the authenticated user required to approve/reject.
        created_at (float): Creation timestamp.
        expires_at (float): Expiration timestamp.
        state (str): ConfirmationState string ('PENDING', 'APPROVED', 'REJECTED', 'EXPIRED', 'CANCELLED', 'INVALID').
        summary (str): Human-readable confirmation description.
        risk_level (str): Aggregated plan risk level.
        step_count (int): Number of steps in plan.
        requires_confirmation (bool): True if plan requires explicit approval.
        is_consumed (bool): Replay protection flag (True once approval/rejection consumed).
        metadata (Dict[str, Any]): Additional context.
    """
    confirmation_id: str
    plan_id: str
    plan_fingerprint: str
    user_id: str
    created_at: float = field(default_factory=time.time)
    expires_at: float = field(default_factory=time.time)
    state: str = ConfirmationState.PENDING.value
    summary: str = ""
    risk_level: str = "SAFE"
    step_count: int = 0
    requires_confirmation: bool = True
    is_consumed: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_expired(self, current_time: Optional[float] = None) -> bool:
        now = current_time if current_time is not None else time.time()
        return now > self.expires_at

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts ConfirmationRequest to a JSON-serializable dictionary.
        """
        return {
            "confirmation_id": self.confirmation_id,
            "plan_id": self.plan_id,
            "plan_fingerprint": self.plan_fingerprint,
            "user_id": self.user_id,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "state": str(self.state),
            "summary": self.summary,
            "risk_level": str(self.risk_level),
            "step_count": self.step_count,
            "requires_confirmation": self.requires_confirmation,
            "is_consumed": self.is_consumed,
            "metadata": dict(self.metadata),
        }
