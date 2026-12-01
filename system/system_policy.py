"""
SystemPolicy Implementation for Part 23 — Read-Only System Information & Computer State Awareness.
Enforces strict read-only policy guidelines, prohibiting system modifications, state mutations,
and process termination. Integrates FilePolicy for filesystem-dependent state queries.
"""

import logging
from typing import Any, Dict, Optional, Tuple, Union
from file.file_policy import FilePolicy
from system.system_definition import SystemOperation

logger = logging.getLogger("MultimodalControl")

PROHIBITED_SYSTEM_ACTIONS = {
    "shutdown", "restart", "reboot", "sleep", "lock",
    "kill", "terminate", "registry", "service", "firewall",
    "install", "uninstall", "exec", "eval", "subprocess", "shell"
}


class SystemPolicy:
    """
    Policy validation engine for read-only system queries and controlled system state operations.
    Guarantees no unauthorized state-altering or arbitrary shell execution requests can pass to execution.
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        file_policy: Optional[FilePolicy] = None,
    ) -> None:
        self.config = config or {}
        self.file_policy = file_policy or FilePolicy(config=self.config)
        self.enabled: bool = bool(self.config.get("enabled", True))

    def validate_operation(
        self,
        operation: Union[SystemOperation, str],
        target_path: Optional[str] = None,
    ) -> Tuple[bool, Optional[str]]:
        """
        Validates if a requested system operation is supported and strictly read-only.
        """
        if not self.enabled:
            return False, "SYSTEM_POLICY_DISABLED: System information queries are disabled in configuration."

        op_str = str(operation).upper()
        if op_str.startswith("SYSTEMOPERATION."):
            op_str = op_str.split(".")[-1]

        valid_ops = {e.value for e in SystemOperation}

        if op_str not in valid_ops:
            return False, f"UNSUPPORTED_SYSTEM_OPERATION: Operation '{op_str}' is not recognized."

        # Re-verify path safety if operation accesses disk/folder
        if op_str in ("DISK_USAGE", "FOLDER_CONTENTS") and target_path:
            is_allowed, resolved, err = self.file_policy.is_path_allowed(target_path)
            if not is_allowed:
                return False, f"POLICY_PATH_REJECTED: {err}"

        return True, None

    def is_modification_action(self, action_name: str) -> bool:
        """
        Checks if an action string attempts system modification or process control.
        """
        if not action_name:
            return False
        clean = action_name.lower().strip()
        for forbidden in PROHIBITED_SYSTEM_ACTIONS:
            if forbidden in clean:
                return True
        return False
