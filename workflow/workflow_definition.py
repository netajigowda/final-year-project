"""
WorkflowDefinition Data Model for Part 27 — Intelligent Task Learning & Workflow Memory.
Represents a complete, learned workflow sequence and its associated execution statistics and ownership.
PURE DATA MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from workflow.workflow_step import WorkflowStep


@dataclass
class WorkflowDefinition:
    """
    Encapsulates a learned workflow template, its trigger, ordered steps, statistics, and owner user binding.

    Attributes:
        workflow_id (str): Unique workflow identifier.
        name (str): Human-readable workflow name.
        description (str): Detailed description or original request text.
        normalized_trigger (str): Lowercase, normalized trigger phrase for matching.
        ordered_steps (List[WorkflowStep]): Sequenced steps required to execute the workflow.
        owner_user_id (str): ID of the user who owns this learned workflow.
        created_at (float): Unix timestamp of workflow creation.
        updated_at (float): Unix timestamp of last update.
        successful_execution_count (int): Total successful replay/execution count.
        failed_execution_count (int): Total failed execution count.
        last_execution_status (str): Outcome of last execution (SUCCESS, FAILED, NEVER_RUN).
        enabled (bool): Whether this workflow is enabled for matching and replay.
        metadata (Dict[str, Any]): Additional operational metadata.
    """

    workflow_id: str
    name: str
    description: str
    normalized_trigger: str
    ordered_steps: List[WorkflowStep]
    owner_user_id: str
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    successful_execution_count: int = 0
    failed_execution_count: int = 0
    last_execution_status: str = "NEVER_RUN"
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.workflow_id or not isinstance(self.workflow_id, str):
            raise ValueError("WorkflowDefinition requires a non-empty string 'workflow_id'.")
        if not self.name or not isinstance(self.name, str):
            raise ValueError("WorkflowDefinition requires a non-empty string 'name'.")
        if not self.normalized_trigger or not isinstance(self.normalized_trigger, str):
            raise ValueError("WorkflowDefinition requires a non-empty string 'normalized_trigger'.")
        self.normalized_trigger = self.normalized_trigger.strip().lower()
        if not self.owner_user_id or not isinstance(self.owner_user_id, str):
            raise ValueError("WorkflowDefinition requires a non-empty string 'owner_user_id'.")
        if not isinstance(self.ordered_steps, list):
            self.ordered_steps = list(self.ordered_steps or [])

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts WorkflowDefinition to a JSON-serializable dictionary.
        """
        return {
            "workflow_id": self.workflow_id,
            "name": self.name,
            "description": self.description,
            "normalized_trigger": self.normalized_trigger,
            "ordered_steps": [s.to_dict() for s in self.ordered_steps],
            "owner_user_id": self.owner_user_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "successful_execution_count": self.successful_execution_count,
            "failed_execution_count": self.failed_execution_count,
            "last_execution_status": self.last_execution_status,
            "enabled": self.enabled,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowDefinition":
        """
        Creates WorkflowDefinition instance from dictionary with validation.
        """
        if not isinstance(data, dict):
            raise TypeError("Data for WorkflowDefinition.from_dict must be a dictionary.")

        raw_steps = data.get("ordered_steps", [])
        steps = [WorkflowStep.from_dict(s) if isinstance(s, dict) else s for s in raw_steps]

        return cls(
            workflow_id=str(data.get("workflow_id", "")),
            name=str(data.get("name", "")),
            description=str(data.get("description", "")),
            normalized_trigger=str(data.get("normalized_trigger", "")),
            ordered_steps=steps,
            owner_user_id=str(data.get("owner_user_id", "")),
            created_at=float(data.get("created_at", time.time())),
            updated_at=float(data.get("updated_at", time.time())),
            successful_execution_count=int(data.get("successful_execution_count", 0)),
            failed_execution_count=int(data.get("failed_execution_count", 0)),
            last_execution_status=str(data.get("last_execution_status", "NEVER_RUN")),
            enabled=bool(data.get("enabled", True)),
            metadata=dict(data.get("metadata", {})),
        )
