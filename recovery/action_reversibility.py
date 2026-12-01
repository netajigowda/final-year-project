"""
ActionReversibility Classifier for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Classifies step intents into reversibility tiers and determines safe inverse operations.
PURE CLASSIFICATION LOGIC ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
from typing import Any, Dict, Optional, Tuple

from recovery.transaction_definition import ActionReversibility

logger = logging.getLogger("MultimodalControl")


class ActionReversibilityClassifier:
    """
    Classifies task step intents and computes safe inverse rollback specifications.
    """

    REVERSIBLE_INTENTS = {
        "CREATE_FILE",
        "CREATE_FOLDER",
        "RENAME_FILE",
        "MOVE_FILE",
        "COPY_FILE",
    }

    PARTIALLY_REVERSIBLE_INTENTS = {
        "OPEN_APPLICATION",
        "OPEN_URL",
        "NEW_TAB",
    }

    IRREVERSIBLE_INTENTS = {
        "DOWNLOAD",
        "SYSTEM_SHUTDOWN",
        "SYSTEM_RESTART",
        "SYSTEM_SLEEP",
        "SYSTEM_LOCK",
        "DELETE_FILE",
        "DELETE_FOLDER",
    }

    def classify_intent(self, intent_str: str) -> ActionReversibility:
        """
        Classifies intent string into ActionReversibility enum.
        """
        upper_intent = str(intent_str).upper()

        if upper_intent in self.IRREVERSIBLE_INTENTS:
            return ActionReversibility.IRREVERSIBLE

        if upper_intent in self.REVERSIBLE_INTENTS:
            return ActionReversibility.REVERSIBLE

        if upper_intent in self.PARTIALLY_REVERSIBLE_INTENTS:
            return ActionReversibility.PARTIALLY_REVERSIBLE

        return ActionReversibility.NON_RECOVERABLE

    def compute_inverse_action(
        self,
        intent_str: str,
        step_params: Dict[str, Any],
        action_result_meta: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Optional[str], Dict[str, Any], Dict[str, Any]]:
        """
        Computes inverse intent string, inverse parameter dictionary, and object verification metadata.
        Returns: (inverse_intent, inverse_params, verification_data)
        """
        upper_intent = str(intent_str).upper()
        meta = action_result_meta or {}
        params = dict(step_params)

        if upper_intent == "CREATE_FILE":
            file_path = params.get("path") or meta.get("path")
            orig_existed = bool(meta.get("original_existed", False))
            return (
                "DELETE_FILE",
                {"path": file_path},
                {
                    "target_path": file_path,
                    "created_by_transaction": True,
                    "original_existed": orig_existed,
                    "expected_action": "DELETE",
                }
            )

        elif upper_intent == "CREATE_FOLDER":
            folder_path = params.get("path") or meta.get("path")
            orig_existed = bool(meta.get("original_existed", False))
            return (
                "DELETE_FOLDER",
                {"path": folder_path},
                {
                    "target_path": folder_path,
                    "created_by_transaction": True,
                    "original_existed": orig_existed,
                    "expected_action": "DELETE",
                }
            )

        elif upper_intent == "RENAME_FILE":
            orig_path = params.get("source") or meta.get("source")
            new_path = params.get("destination") or meta.get("destination") or params.get("path") or meta.get("path")
            return (
                "RENAME_FILE",
                {"source": new_path, "destination": orig_path},
                {
                    "original_path": orig_path,
                    "current_path": new_path,
                    "created_by_transaction": False,
                    "expected_action": "RESTORE_NAME",
                }
            )

        elif upper_intent == "MOVE_FILE":
            orig_path = params.get("source") or meta.get("source")
            new_path = params.get("destination") or meta.get("destination") or params.get("path") or meta.get("path")
            return (
                "MOVE_FILE",
                {"source": new_path, "destination": orig_path},
                {
                    "original_path": orig_path,
                    "current_path": new_path,
                    "created_by_transaction": False,
                    "expected_action": "RESTORE_LOCATION",
                }
            )

        elif upper_intent == "COPY_FILE":
            copied_dest = params.get("destination") or meta.get("destination")
            return (
                "DELETE_FILE",
                {"path": copied_dest},
                {
                    "target_path": copied_dest,
                    "created_by_transaction": True,
                    "original_existed": False,
                    "expected_action": "DELETE_COPIED_DESTINATION",
                }
            )

        elif upper_intent == "NEW_TAB":
            tab_id = params.get("tab_id") or meta.get("tab_id")
            return (
                "CLOSE_TAB",
                {"tab_id": tab_id},
                {
                    "tab_id": tab_id,
                    "created_by_transaction": True,
                    "expected_action": "CLOSE_TAB",
                }
            )

        elif upper_intent == "OPEN_APPLICATION":
            app_name = params.get("app_name") or meta.get("app_name")
            pid = meta.get("pid")
            if pid:
                return (
                    "CLOSE_APPLICATION",
                    {"app_name": app_name, "pid": pid},
                    {"app_name": app_name, "pid": pid, "created_by_transaction": True}
                )
            return None, {}, {"reason": "Application PID not tracked"}

        return None, {}, {"reason": f"Intent '{upper_intent}' has no safe inverse operation."}
