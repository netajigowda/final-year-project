"""
ScheduleStore Implementation for Part 28 — Proactive Task Scheduling & Background Automation Engine.
Thread-safe, JSON-backed persistent storage layer for scheduled tasks with atomic operations and user isolation.
PURE STORAGE LAYER ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import json
import os
import shutil
import tempfile
import threading
import logging
from typing import Dict, List, Optional, Tuple

from automation.scheduled_task import ScheduledTask
from automation.schedule_serializer import ScheduleSerializer

logger = logging.getLogger("MultimodalControl")


class ScheduleStore:
    """
    Thread-safe storage manager for persisting, retrieving, listing, and modifying ScheduledTask records.
    """

    def __init__(self, storage_file: str = "workspace/scheduled_tasks.json") -> None:
        self.storage_file: str = os.path.abspath(storage_file)
        self._lock = threading.RLock()
        self._tasks: Dict[str, ScheduledTask] = {}
        self._ensure_storage_dir()
        self.load_all()

    def _ensure_storage_dir(self) -> None:
        """Ensures storage parent directory exists."""
        dirname = os.path.dirname(self.storage_file)
        if dirname and not os.path.exists(dirname):
            os.makedirs(dirname, exist_ok=True)

    def load_all(self) -> int:
        """Loads all scheduled task definitions from persistent storage."""
        with self._lock:
            self._tasks.clear()
            if not os.path.exists(self.storage_file):
                return 0

            try:
                with open(self.storage_file, "r", encoding="utf-8") as f:
                    content = f.read()

                if not content.strip():
                    return 0

                raw_data = json.loads(content)
                if not isinstance(raw_data, dict):
                    logger.warning("ScheduleStore content is not a dictionary.")
                    return 0

                loaded_count = 0
                for task_id, task_dict in raw_data.items():
                    if isinstance(task_dict, dict):
                        task, err = ScheduleSerializer.deserialize(json.dumps(task_dict))
                        if task and not err:
                            self._tasks[task.task_id] = task
                            loaded_count += 1
                        else:
                            logger.warning(f"ScheduleStore skipped invalid record '{task_id}': {err}")

                logger.info(f"ScheduleStore loaded {loaded_count} scheduled tasks from '{self.storage_file}'.")
                return loaded_count
            except Exception as e:
                logger.error(f"ScheduleStore load error: {e}")
                return 0

    def save_all(self) -> bool:
        """Persists all current scheduled tasks to JSON file using atomic write."""
        with self._lock:
            try:
                self._ensure_storage_dir()
                data_map = {t_id: task.to_dict() for t_id, task in self._tasks.items()}
                json_data = json.dumps(data_map, indent=2)

                dirname = os.path.dirname(self.storage_file)
                fd, tmp_path = tempfile.mkstemp(dir=dirname, suffix=".tmp")
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(json_data)

                shutil.move(tmp_path, self.storage_file)
                return True
            except Exception as e:
                logger.error(f"ScheduleStore atomic save failed: {e}")
                return False

    def save_task(self, task: ScheduledTask) -> Tuple[bool, str]:
        """Saves or updates a ScheduledTask."""
        with self._lock:
            if not task or not task.task_id:
                return False, "INVALID_TASK: Task instance or task_id is invalid."

            self._tasks[task.task_id] = task
            saved = self.save_all()
            if saved:
                return True, f"Successfully saved scheduled task '{task.task_id}'."
            return False, "STORAGE_WRITE_FAILED: Failed to write task to storage file."

    def get_task(self, task_id: str, user_id: Optional[str] = None) -> Optional[ScheduledTask]:
        """Retrieves a ScheduledTask by ID, enforcing optional user isolation."""
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return None
            if user_id and task.owner_user_id != user_id:
                logger.warning(f"ScheduleStore user isolation block: task '{task_id}' owner '{task.owner_user_id}' != request user '{user_id}'.")
                return None
            return task

    def list_tasks_for_user(self, user_id: str, include_disabled: bool = False) -> List[ScheduledTask]:
        """Lists tasks belonging to specified user."""
        with self._lock:
            results = []
            for task in self._tasks.values():
                if task.owner_user_id == user_id:
                    if task.enabled or include_disabled:
                        results.append(task)
            return results

    def list_due_tasks(self, current_time: float) -> List[ScheduledTask]:
        """Lists enabled tasks whose next_run_at is <= current_time."""
        with self._lock:
            due = []
            for task in self._tasks.values():
                if task.enabled and task.next_run_at is not None and task.next_run_at <= current_time:
                    due.append(task)
            return due

    def delete_task(self, task_id: str, user_id: str) -> Tuple[bool, str]:
        """Deletes a task by ID."""
        with self._lock:
            task = self.get_task(task_id, user_id=user_id)
            if not task:
                return False, f"TASK_NOT_FOUND: Scheduled task '{task_id}' does not exist or user unauthorized."

            del self._tasks[task_id]
            self.save_all()
            return True, f"Successfully deleted scheduled task '{task_id}'."

    def disable_task(self, task_id: str, user_id: Optional[str] = None) -> Tuple[bool, str]:
        """Disables a task."""
        with self._lock:
            task = self.get_task(task_id, user_id=user_id)
            if not task:
                return False, f"TASK_NOT_FOUND: Scheduled task '{task_id}' does not exist or user unauthorized."

            task.enabled = False
            task.last_status = "DISABLED"
            self.save_all()
            return True, f"Successfully disabled scheduled task '{task_id}'."

    def update_execution_stats(
        self,
        task_id: str,
        success: bool,
        last_run_at: float,
        next_run_at: Optional[float] = None,
    ) -> None:
        """Updates execution counters and status after a run attempt."""
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return

            task.execution_count += 1
            task.last_run_at = last_run_at

            if success:
                task.failed_count = 0
                task.last_status = "SUCCESS"
            else:
                task.failed_count += 1
                task.last_status = "FAILED"

            if task.trigger_type == "ONE_SHOT":
                task.enabled = False
                task.next_run_at = None
            else:
                task.next_run_at = next_run_at

            self.save_all()
