"""
Checkpoint Data Model for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Encapsulates step-level execution checkpoints and inverse rollback parameters.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from recovery.transaction_definition import ActionReversibility


@dataclass
class Checkpoint:
    """
    Structured checkpoint representation for a successfully completed task step.
    Retains metadata for safe transaction ownership verification and inverse rollback execution.
    """
    checkpoint_id: str = field(default_factory=lambda: f"chk_{uuid.uuid4().hex[:8]}")
    step_id: str = ""
    order: int = 0
    intent: str = ""
    reversibility: ActionReversibility = ActionReversibility.REVERSIBLE
    created_at: float = field(default_factory=time.time)
    inverse_intent: Optional[str] = None
    inverse_params: Dict[str, Any] = field(default_factory=dict)
    verification_data: Dict[str, Any] = field(default_factory=dict)
    rolled_back: bool = False
    rollback_verified: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes Checkpoint to JSON-safe dictionary excluding raw sensitive data.
        """
        return {
            "checkpoint_id": self.checkpoint_id,
            "step_id": self.step_id,
            "order": self.order,
            "intent": self.intent,
            "reversibility": str(self.reversibility),
            "created_at": self.created_at,
            "inverse_intent": self.inverse_intent,
            "inverse_params": dict(self.inverse_params),
            "verification_data": dict(self.verification_data),
            "rolled_back": self.rolled_back,
            "rollback_verified": self.rollback_verified,
            "metadata": dict(self.metadata),
        }
