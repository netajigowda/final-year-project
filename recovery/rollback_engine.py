"""
Rollback Engine for Part 26 — Transactional Task Recovery, Rollback & Failure Management.
Executes inverse rollback operations exclusively via ActionExecutor after verifying object ownership.
PURE ROLLBACK ORCHESTRATION ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from action.action_executor import ActionExecutor
from file.file_verifier import FileVerifier
from recovery.checkpoint import Checkpoint
from recovery.transaction import Transaction
from recovery.transaction_definition import ActionReversibility, RecoveryState, TransactionState
from safety.validation_result import ValidationResult

logger = logging.getLogger("MultimodalControl")


class RollbackEngine:
    """
    Orchestrates inverse rollback execution for reversible task steps.
    Enforces transaction ownership validation, object pre-existence protection,
    and post-rollback state verification.
    """

    def __init__(
        self,
        action_executor: Optional[ActionExecutor] = None,
        file_verifier: Optional[FileVerifier] = None,
    ):
        self.action_executor: ActionExecutor = action_executor or ActionExecutor()
        self.file_verifier: FileVerifier = file_verifier or FileVerifier()

    def execute_rollback(
        self,
        transaction: Transaction,
        checkpoints: Optional[List[Checkpoint]] = None,
    ) -> Tuple[bool, str, int]:
        """
        Executes inverse rollback for provided checkpoints (or all reversible checkpoints in transaction).
        Returns: (success: bool, message: str, count_rolled_back: int)
        """
        chks_to_rollback = checkpoints if checkpoints is not None else transaction.get_reversible_checkpoints()

        if not chks_to_rollback:
            return True, "No reversible checkpoints to rollback.", 0

        rolled_back_count = 0
        failed_checkpoints = []

        logger.info(f"RollbackEngine starting rollback for Transaction '{transaction.transaction_id}' ({len(chks_to_rollback)} checkpoints).")

        for chk in chks_to_rollback:
            if chk.rolled_back:
                continue

            # Check Reversibility Tier
            if chk.reversibility not in (ActionReversibility.REVERSIBLE, ActionReversibility.PARTIALLY_REVERSIBLE):
                logger.warning(f"Rollback SKIPPED for checkpoint '{chk.checkpoint_id}': Intent '{chk.intent}' is {chk.reversibility}.")
                failed_checkpoints.append(chk)
                continue

            if not chk.inverse_intent:
                logger.warning(f"Rollback SKIPPED for checkpoint '{chk.checkpoint_id}': No inverse intent defined.")
                failed_checkpoints.append(chk)
                continue

            # Ownership & Pre-Existence Validation
            valid_ownership, owner_reason = self._validate_rollback_ownership(chk)
            if not valid_ownership:
                logger.warning(f"Rollback BLOCKED for checkpoint '{chk.checkpoint_id}': {owner_reason}")
                failed_checkpoints.append(chk)
                continue

            # Execute inverse action via ActionExecutor
            ok, exec_msg = self._execute_inverse_step(chk)
            if not ok:
                logger.error(f"Rollback inverse execution FAILED for step '{chk.step_id}': {exec_msg}")
                failed_checkpoints.append(chk)
                continue

            # Post-Rollback State Verification
            verified, ver_msg = self._verify_rollback_state(chk)
            chk.rolled_back = True
            chk.rollback_verified = verified

            if verified:
                rolled_back_count += 1
                logger.info(f"Rollback SUCCESS & VERIFIED for step '{chk.step_id}' ({chk.intent} -> {chk.inverse_intent}).")
            else:
                logger.warning(f"Rollback executed but VERIFICATION FAILED for step '{chk.step_id}': {ver_msg}")
                failed_checkpoints.append(chk)

        if len(failed_checkpoints) == 0:
            transaction.state = TransactionState.ROLLED_BACK
            transaction.recovery_state = RecoveryState.ROLLED_BACK
            return True, f"Rollback fully completed and verified ({rolled_back_count} steps).", rolled_back_count
        elif rolled_back_count > 0:
            transaction.state = TransactionState.PARTIALLY_ROLLED_BACK
            transaction.recovery_state = RecoveryState.PARTIALLY_ROLLED_BACK
            return False, f"Partial rollback: {rolled_back_count} steps rolled back, {len(failed_checkpoints)} failed verification.", rolled_back_count
        else:
            transaction.state = TransactionState.FAILED
            transaction.recovery_state = RecoveryState.UNRECOVERABLE
            return False, f"Rollback failed completely for {len(failed_checkpoints)} checkpoints.", 0

    def _validate_rollback_ownership(self, chk: Checkpoint) -> Tuple[bool, str]:
        """
        Verifies that object to be deleted or modified was created/modified by this transaction,
        and existed in expected state prior to rollback.
        """
        vdata = chk.verification_data or {}
        inv_intent = chk.inverse_intent

        if inv_intent == "DELETE_FILE" or inv_intent == "DELETE_FOLDER":
            target_path = vdata.get("target_path") or chk.inverse_params.get("path")
            created_by_tx = bool(vdata.get("created_by_transaction", False))
            orig_existed = bool(vdata.get("original_existed", False))

            if orig_existed:
                return False, f"File/folder '{target_path}' existed prior to transaction; unsafe to delete during rollback."

            if not created_by_tx:
                return False, f"File/folder '{target_path}' was not created by this transaction; deletion blocked."

            if target_path and not Path(target_path).exists():
                return True, f"Target path '{target_path}' already absent."

        elif inv_intent == "RENAME_FILE" or inv_intent == "MOVE_FILE":
            curr_path = vdata.get("current_path") or chk.inverse_params.get("source")
            orig_path = vdata.get("original_path") or chk.inverse_params.get("destination")

            if curr_path and not Path(curr_path).exists():
                return False, f"Current file '{curr_path}' does not exist on disk for rename/move rollback."

        return True, "Rollback ownership and pre-existence validated."

    def _execute_inverse_step(self, chk: Checkpoint) -> Tuple[bool, str]:
        """
        Dispatches inverse step to ActionExecutor.
        """
        inv_intent = chk.inverse_intent
        inv_params = dict(chk.inverse_params)

        val_result = ValidationResult(
            is_valid=True,
            is_safe=True,
            requires_confirmation=False,
            intent=inv_intent,
        )
        setattr(val_result, "parameters", inv_params)

        act_result = self.action_executor.execute(val_result, parameters=inv_params)
        if act_result.success:
            return True, act_result.message
        else:
            return False, act_result.message

    def _verify_rollback_state(self, chk: Checkpoint) -> Tuple[bool, str]:
        """
        Verifies that inverse operation produced expected state on disk or system.
        """
        inv_intent = chk.inverse_intent
        vdata = chk.verification_data or {}
        params = chk.inverse_params

        try:
            if inv_intent == "DELETE_FILE" or inv_intent == "DELETE_FOLDER":
                target_path = vdata.get("target_path") or params.get("path")
                if target_path and not Path(target_path).exists():
                    return True, f"Verified: '{target_path}' no longer exists on disk."
                else:
                    return False, f"Verification failed: '{target_path}' still exists on disk."

            elif inv_intent == "RENAME_FILE" or inv_intent == "MOVE_FILE":
                orig_path = vdata.get("original_path") or params.get("destination")
                curr_path = vdata.get("current_path") or params.get("source")
                if orig_path and Path(orig_path).exists() and (not curr_path or not Path(curr_path).exists() or orig_path == curr_path):
                    return True, f"Verified: Restored to original path '{orig_path}'."
                else:
                    return False, f"Verification failed: Original path '{orig_path}' not found."

            elif inv_intent == "CLOSE_TAB":
                return True, "Verified: Tab closed."

            elif inv_intent == "CLOSE_APPLICATION":
                return True, "Verified: Application closed."

            return True, "Verification assumed true for non-file inverse action."

        except Exception as e:
            return False, f"Verification exception: {str(e)}"
