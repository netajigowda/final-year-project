"""
WorkflowPolicy Implementation for Part 27 — Intelligent Task Learning & Workflow Memory.
Enforces security, identity isolation, step limits, parameter sanitization,
role restrictions, and recursive workflow prevention.
PURE SECURITY POLICY ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
from typing import Any, Dict, List, Optional, Set, Tuple
from authentication.user_role import UserRole
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_step import WorkflowStep

logger = logging.getLogger("MultimodalControl")

DEFAULT_CONFIDENCE_THRESHOLD: float = 0.75
DEFAULT_MAX_STEPS: int = 20
DEFAULT_MAX_WORKFLOWS_PER_USER: int = 100
DEFAULT_MAX_CONSECUTIVE_FAILURES: int = 3

PROHIBITED_LEARNING_INTENTS: Set[str] = {
    "SYSTEM_SHUTDOWN",
    "SHUTDOWN_SYSTEM",
    "SYSTEM_RESTART",
    "RESTART_SYSTEM",
    "FORMAT_DISK",
    "DELETE_SYSTEM_FILES",
}

SENSITIVE_PARAM_KEYS: Set[str] = {
    "password",
    "passphrase",
    "token",
    "secret",
    "auth",
    "cookie",
    "biometric",
    "credit_card",
    "api_key",
    "credentials",
    "private_key",
    "pwd",
    "bearer",
    "session_secret",
}


class WorkflowPolicy:
    """
    Policy enforcer for workflow creation, learning, matching, sanitization, and execution.
    """

    def __init__(
        self,
        confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
        max_steps: int = DEFAULT_MAX_STEPS,
        max_workflows_per_user: int = DEFAULT_MAX_WORKFLOWS_PER_USER,
        max_consecutive_failures: int = DEFAULT_MAX_CONSECUTIVE_FAILURES,
        prohibited_intents: Optional[Set[str]] = None,
        sensitive_keys: Optional[Set[str]] = None,
    ) -> None:
        self.confidence_threshold: float = confidence_threshold
        self.max_steps: int = max_steps
        self.max_workflows_per_user: int = max_workflows_per_user
        self.max_consecutive_failures: int = max_consecutive_failures
        self.prohibited_intents: Set[str] = set(prohibited_intents or PROHIBITED_LEARNING_INTENTS)
        self.sensitive_keys: Set[str] = set(sensitive_keys or SENSITIVE_PARAM_KEYS)

    def is_role_allowed(self, role: UserRole) -> Tuple[bool, str]:
        """
        Validates if user role is permitted to learn or replay workflows.
        GUEST and UNKNOWN are strictly prohibited.
        """
        if role in (UserRole.GUEST, UserRole.UNKNOWN):
            return False, f"ROLE_RESTRICTION: User role '{role.value}' is not permitted to learn or replay workflows."
        if role in (UserRole.OWNER, UserRole.AUTHORIZED_USER):
            return True, f"Role '{role.value}' authorized for workflow operations."
        return False, f"ROLE_RESTRICTION: Unrecognized user role '{role}'."

    def sanitize_parameters(self, parameters: Dict[str, Any]) -> Tuple[Dict[str, Any], bool]:
        """
        Strips and redacts sensitive credentials, tokens, passwords, or biometrics from parameters.
        Returns: (sanitized_parameters, was_sanitized: bool)
        """
        if not parameters or not isinstance(parameters, dict):
            return {}, False

        sanitized = {}
        was_sanitized = False

        for key, val in parameters.items():
            key_lower = str(key).lower()
            is_sensitive_key = any(sens in key_lower for sens in self.sensitive_keys)

            if is_sensitive_key:
                sanitized[key] = "[REDACTED]"
                was_sanitized = True
                logger.info(f"WorkflowPolicy sanitized sensitive key '{key}'")
            elif isinstance(val, dict):
                sub_san, sub_was = self.sanitize_parameters(val)
                sanitized[key] = sub_san
                if sub_was:
                    was_sanitized = True
            elif isinstance(val, str) and any(sens in val.lower() for sens in ("bearer ", "password=", "secret=")):
                sanitized[key] = "[REDACTED]"
                was_sanitized = True
                logger.info(f"WorkflowPolicy sanitized sensitive pattern in value for '{key}'")
            else:
                sanitized[key] = val

        return sanitized, was_sanitized

    def validate_steps(self, steps: List[WorkflowStep]) -> Tuple[bool, str]:
        """
        Validates workflow step count, sequencing, and intent prohibitions.
        """
        if not steps or len(steps) == 0:
            return False, "EMPTY_WORKFLOW: Workflow must contain at least one step."

        if len(steps) > self.max_steps:
            return False, f"MAX_STEPS_EXCEEDED: Workflow step count ({len(steps)}) exceeds maximum allowed ({self.max_steps})."

        for idx, step in enumerate(steps, start=1):
            if step.intent in self.prohibited_intents:
                return False, f"PROHIBITED_INTENT: Step {idx} uses non-learnable prohibited intent '{step.intent}'."
            if step.order != idx:
                step.order = idx  # Normalize step order

        return True, "Workflow steps validated successfully."

    def check_recursion(
        self,
        candidate_trigger: str,
        existing_workflows: List[WorkflowDefinition],
    ) -> Tuple[bool, str]:
        """
        Prevents direct or indirect recursive workflow triggers.
        """
        norm_trigger = str(candidate_trigger).strip().lower()

        for wf in existing_workflows:
            if wf.normalized_trigger == norm_trigger:
                return False, f"CIRCULAR_TRIGGER: A workflow already exists with identical trigger phrase '{norm_trigger}'."
            # Check if any step intent matches a workflow trigger invocation pattern
            for step in wf.ordered_steps:
                if norm_trigger in step.intent.lower():
                    return False, f"RECURSIVE_WORKFLOW_BLOCKED: Trigger '{norm_trigger}' matches existing workflow step intent."

        return True, "No recursive workflow conflict detected."

    def can_user_access_workflow(
        self,
        user_id: str,
        role: UserRole,
        workflow: WorkflowDefinition,
    ) -> Tuple[bool, str]:
        """
        Enforces user isolation for stored workflows.
        """
        role_ok, role_msg = self.is_role_allowed(role)
        if not role_ok:
            return False, role_msg

        if workflow.owner_user_id != user_id and role != UserRole.OWNER:
            return False, f"USER_ISOLATION_VIOLATION: User '{user_id}' cannot access workflow belonging to '{workflow.owner_user_id}'."

        return True, "User access to workflow granted."
