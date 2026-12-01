"""
AuthorizationManager for Part 17 — Multi-User Authentication & Authorization.
Evaluates user role permissions for specific intents and TaskPlans.
PURE AUTHORIZATION LOGIC ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from typing import Any, Optional, Set, Tuple, Union
from assistant.assistant_intent import AssistantIntent
from planner.task_plan import TaskPlan
from authentication.user import User
from authentication.user_role import UserRole


class AuthorizationManager:
    """
    Evaluates whether an authenticated User with a given UserRole is authorized
    to request or execute a specific AssistantIntent or TaskPlan.
    """

    GUEST_PERMITTED_INTENTS: Set[str] = {
        "NONE",
        "CONVERSATION",
        "SEARCH",
        "SCROLL_UP",
        "SCROLL_DOWN",
        "GO_BACK",
        "GO_FORWARD",
        "REFRESH",
        "GET_BATTERY_STATUS",
        "GET_CPU_USAGE",
        "GET_MEMORY_USAGE",
        "GET_DISK_USAGE",
        "GET_SYSTEM_INFORMATION",
        "GET_OS_INFORMATION",
    }

    RESTRICTED_ADMIN_INTENTS: Set[str] = {
        "REGISTER_USER",
        "DISABLE_USER",
        "REMOVE_USER",
        "CONFIGURE_SECURITY",
    }

    def __init__(self, audit_logger: Optional[Any] = None):
        self.audit_logger = audit_logger

    def is_authorized(
        self,
        user: Optional[User],
        intent: Union[AssistantIntent, str],
        plan: Optional[TaskPlan] = None,
    ) -> Tuple[bool, str]:
        """
        Determines if user is authorized for intent or plan.
        Returns: (is_authorized: bool, reason: str)
        """
        is_auth, reason = self._eval_authorization(user, intent, plan)
        if self.audit_logger:
            try:
                intent_str = str(intent.value if isinstance(intent, AssistantIntent) else intent).upper()
                self.audit_logger.log_authorization(
                    allowed=is_auth,
                    user_id=user.user_id if user else None,
                    role=str(user.role) if user else "UNKNOWN",
                    intent=intent_str,
                    message=reason,
                )
            except Exception as e:
                # Fail-closed logging: logger error must not alter is_auth decision
                pass
        return is_auth, reason

    def _eval_authorization(
        self,
        user: Optional[User],
        intent: Union[AssistantIntent, str],
        plan: Optional[TaskPlan] = None,
    ) -> Tuple[bool, str]:
        if user is None:
            return False, "Authorization REJECTED: User is None (unauthenticated)."

        if not user.is_active:
            return False, f"Authorization REJECTED: User '{user.display_name}' account is inactive."

        if user.role.is_unknown:
            return False, f"Authorization REJECTED: User '{user.display_name}' has UNKNOWN role."

        intent_str = str(intent.value if isinstance(intent, AssistantIntent) else intent).upper()

        # Check GUEST role permissions
        if user.role.is_guest:
            if intent_str not in self.GUEST_PERMITTED_INTENTS:
                return False, f"Authorization REJECTED: GUEST role is restricted from intent '{intent_str}'."

            if plan and plan.steps:
                for step in plan.steps:
                    step_intent = str(step.intent.value if isinstance(step.intent, AssistantIntent) else step.intent).upper()
                    if step_intent not in self.GUEST_PERMITTED_INTENTS:
                        return False, f"Authorization REJECTED: GUEST role cannot execute plan step with intent '{step_intent}'."

            return True, f"Authorization GRANTED: GUEST permitted for '{intent_str}'."

        # Check AUTHORIZED_USER role permissions
        if user.role == UserRole.AUTHORIZED_USER:
            if intent_str in self.RESTRICTED_ADMIN_INTENTS:
                return False, f"Authorization REJECTED: AUTHORIZED_USER role cannot perform administrative intent '{intent_str}'."

            if plan and plan.steps:
                for step in plan.steps:
                    step_intent = str(step.intent.value if isinstance(step.intent, AssistantIntent) else step.intent).upper()
                    if step_intent in self.RESTRICTED_ADMIN_INTENTS:
                        return False, f"Authorization REJECTED: AUTHORIZED_USER cannot execute administrative step intent '{step_intent}'."

            return True, f"Authorization GRANTED: AUTHORIZED_USER permitted for '{intent_str}'."

        # Check OWNER role permissions
        if user.role.is_owner:
            return True, f"Authorization GRANTED: OWNER permitted for '{intent_str}'."

        return False, f"Authorization REJECTED: Unrecognized user role '{user.role}'."
