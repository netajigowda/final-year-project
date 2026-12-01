"""
Transaction Model for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Tracks transaction lifecycle, checkpoints, user binding, and recovery status.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from recovery.checkpoint import Checkpoint
from recovery.transaction_definition import ActionReversibility, RecoveryState, TransactionState


@dataclass
class Transaction:
    """
    Transaction container representing a single multi-step task plan execution.
    Tracks checkpoints, completed steps, failed steps, retry history, and rollback states.
    """
    transaction_id: str = field(default_factory=lambda: f"tx_{uuid.uuid4().hex[:8]}")
    plan_id: str = ""
    user_id: Optional[str] = None
    user_role: Optional[str] = None
    started_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    state: TransactionState = TransactionState.ACTIVE
    recovery_state: RecoveryState = RecoveryState.NOT_REQUIRED
    checkpoints: List[Checkpoint] = field(default_factory=list)
    failed_step_id: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_checkpoint(self, checkpoint: Checkpoint) -> None:
        """Appends a completed step checkpoint to transaction history."""
        self.checkpoints.append(checkpoint)

    def get_reversible_checkpoints(self) -> List[Checkpoint]:
        """
        Returns list of completed checkpoints that are classified as REVERSIBLE or PARTIALLY_REVERSIBLE,
        ordered in reverse execution order (LIFO) for rollback.
        """
        rev = []
        for chk in reversed(self.checkpoints):
            if not chk.rolled_back and chk.reversibility in (ActionReversibility.REVERSIBLE, ActionReversibility.PARTIALLY_REVERSIBLE):
                rev.append(chk)
        return rev

    def has_irreversible_actions(self) -> bool:
        """
        Returns True if any executed checkpoint in transaction is IRREVERSIBLE or NON_RECOVERABLE.
        """
        return any(
            chk.reversibility in (ActionReversibility.IRREVERSIBLE, ActionReversibility.NON_RECOVERABLE)
            for chk in self.checkpoints
        )

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes Transaction model into JSON-safe dictionary.
        Excludes raw sensitive data, tokens, passwords, and biometric vectors.
        """
        return {
            "transaction_id": self.transaction_id,
            "plan_id": self.plan_id,
            "user_id": self.user_id,
            "user_role": self.user_role,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "state": str(self.state),
            "recovery_state": str(self.recovery_state),
            "checkpoints": [c.to_dict() for c in self.checkpoints],
            "failed_step_id": self.failed_step_id,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "metadata": dict(self.metadata),
        }
