"""
WorkflowMemory Implementation for Part 27 — Intelligent Task Learning & Workflow Memory.
Provides isolated in-memory and JSON storage for learned WorkflowDefinition objects.
PURE STORAGE SYSTEM ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_serializer import WorkflowSerializer

logger = logging.getLogger("MultimodalControl")


class WorkflowMemory:
    """
    Isolated storage repository managing learned workflows per user.
    """

    def __init__(self, storage_path: Optional[Path] = None) -> None:
        self._workflows: Dict[str, WorkflowDefinition] = {}
        self.storage_path: Optional[Path] = storage_path
        if self.storage_path and self.storage_path.exists():
            self.load_from_file(self.storage_path)

    def save_workflow(self, workflow: WorkflowDefinition) -> Tuple[bool, str]:
        """
        Stores or updates a workflow in memory.
        """
        if not isinstance(workflow, WorkflowDefinition):
            return False, "INVALID_OBJECT: Workflow memory requires WorkflowDefinition instance."

        self._workflows[workflow.workflow_id] = workflow
        logger.info(f"WorkflowMemory stored workflow '{workflow.name}' (id={workflow.workflow_id}, owner={workflow.owner_user_id})")

        if self.storage_path:
            self.save_to_file(self.storage_path)

        return True, f"Workflow '{workflow.workflow_id}' saved successfully."

    def get_workflow(self, workflow_id: str, user_id: Optional[str] = None) -> Optional[WorkflowDefinition]:
        """
        Retrieves a workflow by ID, optionally validating owner user_id.
        """
        wf = self._workflows.get(workflow_id)
        if not wf:
            return None
        if user_id and wf.owner_user_id != user_id:
            logger.warning(f"WorkflowMemory blocked access: Workflow '{workflow_id}' owner '{wf.owner_user_id}' != request user '{user_id}'.")
            return None
        return wf

    def list_workflows_for_user(self, user_id: str, include_disabled: bool = False) -> List[WorkflowDefinition]:
        """
        Returns all workflows belonging strictly to the specified user_id.
        """
        if not user_id:
            return []
        user_wfs = [
            wf for wf in self._workflows.values()
            if wf.owner_user_id == user_id and (include_disabled or wf.enabled)
        ]
        return user_wfs

    def update_execution_stats(self, workflow_id: str, success: bool) -> bool:
        """
        Updates successful/failed execution statistics for a workflow.
        """
        wf = self._workflows.get(workflow_id)
        if not wf:
            return False

        if success:
            wf.successful_execution_count += 1
            wf.last_execution_status = "SUCCESS"
        else:
            wf.failed_execution_count += 1
            wf.last_execution_status = "FAILED"

        if self.storage_path:
            self.save_to_file(self.storage_path)

        return True

    def disable_workflow(self, workflow_id: str, user_id: Optional[str] = None) -> Tuple[bool, str]:
        """
        Disables a workflow so it cannot be matched or replayed.
        """
        wf = self.get_workflow(workflow_id, user_id=user_id)
        if not wf:
            return False, f"WORKFLOW_NOT_FOUND: Workflow '{workflow_id}' not found or access denied."

        wf.enabled = False
        logger.info(f"WorkflowMemory disabled workflow '{workflow_id}'.")
        if self.storage_path:
            self.save_to_file(self.storage_path)
        return True, f"Workflow '{workflow_id}' disabled successfully."

    def delete_workflow(self, workflow_id: str, user_id: Optional[str] = None) -> Tuple[bool, str]:
        """
        Deletes a workflow from memory.
        """
        wf = self.get_workflow(workflow_id, user_id=user_id)
        if not wf:
            return False, f"WORKFLOW_NOT_FOUND: Workflow '{workflow_id}' not found or access denied."

        del self._workflows[workflow_id]
        logger.info(f"WorkflowMemory deleted workflow '{workflow_id}'.")
        if self.storage_path:
            self.save_to_file(self.storage_path)
        return True, f"Workflow '{workflow_id}' deleted successfully."

    def clear(self) -> None:
        """
        Clears all in-memory workflows.
        """
        self._workflows.clear()

    def save_to_file(self, file_path: Path) -> bool:
        """
        Persists in-memory workflows to a JSON file safely.
        """
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            wfs_list = list(self._workflows.values())
            json_str = WorkflowSerializer.serialize_list(wfs_list, indent=2)
            file_path.write_text(json_str, encoding="utf-8")
            return True
        except Exception as e:
            logger.error(f"WorkflowMemory save_to_file error: {e}")
            return False

    def load_from_file(self, file_path: Path) -> bool:
        """
        Loads workflows from a JSON file safely.
        """
        try:
            if not file_path.exists():
                return False
            json_str = file_path.read_text(encoding="utf-8")
            wfs, err = WorkflowSerializer.deserialize_list(json_str)
            if err:
                logger.warning(f"WorkflowMemory load_from_file warnings: {err}")
            for wf in wfs:
                self._workflows[wf.workflow_id] = wf
            return True
        except Exception as e:
            logger.error(f"WorkflowMemory load_from_file error: {e}")
            return False
