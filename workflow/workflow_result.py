"""
WorkflowResult Data Model for Part 27 — Intelligent Task Learning & Workflow Memory.
Structured result object for workflow matching, learning, validation, serialization, and replay.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from workflow.workflow_definition import WorkflowDefinition


@dataclass
class WorkflowResult:
    """
    Result object returned by WorkflowManager, WorkflowMatcher, and WorkflowMemory operations.

    Attributes:
        success (bool): Whether the workflow operation succeeded.
        operation (str): Workflow operation type (MATCH, LEARN, REPLAY, DELETE, DISABLE, VALIDATE).
        workflow_id (Optional[str]): Target workflow ID.
        matched_workflow (Optional[WorkflowDefinition]): Matched workflow definition if any.
        confidence (float): Match confidence score (0.0 to 1.0).
        reason (str): Description or explanation for result/match.
        task_plan (Optional[Any]): Reconstructed TaskPlan object for replay.
        error (Optional[str]): Error code or reason if operation failed.
        timestamp (float): Timestamp of operation result.
        metadata (Dict[str, Any]): Additional operational metadata.
    """

    success: bool
    operation: str
    workflow_id: Optional[str] = None
    matched_workflow: Optional[WorkflowDefinition] = None
    confidence: float = 0.0
    reason: str = ""
    task_plan: Optional[Any] = None
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts WorkflowResult to a JSON-serializable dictionary.
        """
        return {
            "success": self.success,
            "operation": self.operation,
            "workflow_id": self.workflow_id,
            "matched_workflow": self.matched_workflow.to_dict() if self.matched_workflow else None,
            "confidence": self.confidence,
            "reason": self.reason,
            "error": self.error,
            "timestamp": self.timestamp,
            "metadata": dict(self.metadata),
        }
