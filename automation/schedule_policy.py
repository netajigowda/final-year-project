"""
SchedulePolicy Implementation for Part 28 — Proactive Task Scheduling & Background Automation Engine.
Enforces security, identity isolation, role permissions, rate limits, and prohibited intent controls.
PURE SECURITY POLICY ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
from typing import Optional, Set, Tuple
from authentication.user_role import UserRole
from automation.scheduled_task import ScheduledTask

logger = logging.getLogger("MultimodalControl")

DEFAULT_MAX_TASKS_PER_USER: int = 50
DEFAULT_MIN_INTERVAL_SECONDS: float = 10.0
DEFAULT_MAX_CONSECUTIVE_FAILURES: int = 3

PROHIBITED_SCHEDULED_INTENTS: Set[str] = {
    "SYSTEM_SHUTDOWN",
    "SHUTDOWN_SYSTEM",
    "SYSTEM_RESTART",
    "RESTART_SYSTEM",
    "FORMAT_DISK",
    "DELETE_SYSTEM_FILES",
    "ADMIN_ELEVATION",
}


class SchedulePolicy:
    """
    Policy enforcer for scheduled task creation, execution gating, user isolation, and security constraints.
    """

    def __init__(
        self,
        max_tasks_per_user: int = DEFAULT_MAX_TASKS_PER_USER,
        min_interval_seconds: float = DEFAULT_MIN_INTERVAL_SECONDS,
        max_consecutive_failures: int = DEFAULT_MAX_CONSECUTIVE_FAILURES,
        prohibited_intents: Optional[Set[str]] = None,
    ) -> None:
        self.max_tasks_per_user: int = max_tasks_per_user
        self.min_interval_seconds: float = min_interval_seconds
        self.max_consecutive_failures: int = max_consecutive_failures
        self.prohibited_intents: Set[str] = set(prohibited_intents or PROHIBITED_SCHEDULED_INTENTS)

    def is_role_allowed(self, role: UserRole) -> Tuple[bool, str]:
        """
        Validates whether user role is permitted to create, manage, or trigger scheduled tasks.
        GUEST and UNKNOWN are strictly prohibited.
        """
        if role in (UserRole.GUEST, UserRole.UNKNOWN):
            return False, f"ROLE_RESTRICTION: User role '{role.value}' is not permitted to manage scheduled tasks."
        if role in (UserRole.OWNER, UserRole.AUTHORIZED_USER):
            return True, f"Role '{role.value}' authorized for scheduling operations."
        return False, f"ROLE_RESTRICTION: Unrecognized user role '{role}'."

    def validate_task_definition(self, task: ScheduledTask, user_active_count: int) -> Tuple[bool, str]:
        """
        Validates task attributes, limits, intervals, and intent prohibitions.
        """
        if user_active_count >= self.max_tasks_per_user:
            return False, f"MAX_TASKS_EXCEEDED: Scheduled task count ({user_active_count}) meets maximum limit ({self.max_tasks_per_user})."

        # Check prohibited intent keywords in target request
        request_upper = str(task.target_request).upper()
        for prohibited in self.prohibited_intents:
            if prohibited in request_upper:
                return False, f"PROHIBITED_INTENT: Target request contains prohibited intent '{prohibited}'."

        # Check interval bounds for ONE_SHOT / INTERVAL
        if task.trigger_type in ("ONE_SHOT", "INTERVAL") and task.delay_seconds is not None:
            if task.delay_seconds < self.min_interval_seconds:
                return False, f"MIN_INTERVAL_VIOLATION: Delay/interval ({task.delay_seconds}s) is less than minimum allowed ({self.min_interval_seconds}s)."

        return True, "ScheduledTask definition validated successfully."

    def can_user_access_task(
        self,
        user_id: str,
        role: UserRole,
        task: ScheduledTask,
    ) -> Tuple[bool, str]:
        """
        Enforces user isolation for scheduled task management.
        """
        role_ok, role_msg = self.is_role_allowed(role)
        if not role_ok:
            return False, role_msg

        if task.owner_user_id != user_id and role != UserRole.OWNER:
            return False, f"USER_ISOLATION_VIOLATION: User '{user_id}' cannot access task belonging to '{task.owner_user_id}'."

        return True, "User access to scheduled task granted."
