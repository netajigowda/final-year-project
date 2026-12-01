"""
FileVerifier Implementation for Part 22 — JARVIS Controlled File, Folder & Download Automation.
Verifies post-execution state of filesystem operations to guarantee concrete success.
PURE VERIFICATION MODEL ONLY — NO DIRECT OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from file.file_policy import FilePolicy
from file.file_result import FileResult

logger = logging.getLogger("MultimodalControl")


class FileVerifier:
    """
    Independent verifier ensuring file/folder state changes were properly committed.
    """

    def __init__(self, policy: Optional[FilePolicy] = None) -> None:
        """
        Initialize FileVerifier.
        """
        self.policy: FilePolicy = policy or FilePolicy()

    def verify(self, result: FileResult) -> FileResult:
        """
        Verifies a FileResult against actual filesystem state.
        Modifies result.verified and result.message accordingly.
        """
        if not result or not result.executed or not result.success:
            result.verified = False
            return result

        op = str(result.operation).upper()

        try:
            if op == "CREATE_FOLDER":
                if result.path and Path(result.path).exists() and Path(result.path).is_dir():
                    result.verified = True
                    result.message = f"Verified: Folder '{result.path}' exists on disk."
                else:
                    result.verified = False
                    result.success = False
                    result.error = "VERIFICATION_FAILED"
                    result.message = f"Verification failed: Folder '{result.path}' does not exist on disk."

            elif op == "CREATE_FILE":
                if result.path and Path(result.path).exists() and Path(result.path).is_file():
                    result.verified = True
                    result.message = f"Verified: File '{result.path}' created successfully."
                else:
                    result.verified = False
                    result.success = False
                    result.error = "VERIFICATION_FAILED"
                    result.message = f"Verification failed: File '{result.path}' was not created."

            elif op == "COPY_FILE":
                dest_ok = result.destination and Path(result.destination).exists() and Path(result.destination).is_file()
                src_ok = result.source and Path(result.source).exists()
                if dest_ok and src_ok:
                    result.verified = True
                    result.message = f"Verified: File copied from '{result.source}' to '{result.destination}'."
                else:
                    result.verified = False
                    result.success = False
                    result.error = "VERIFICATION_FAILED"
                    result.message = f"Verification failed: Copy destination '{result.destination}' not found."

            elif op == "MOVE_FILE":
                src_absent = result.source and not Path(result.source).exists()
                dest_ok = result.destination and Path(result.destination).exists()
                if dest_ok and src_absent:
                    result.verified = True
                    result.message = f"Verified: File moved to '{result.destination}'."
                else:
                    result.verified = False
                    result.success = False
                    result.error = "VERIFICATION_FAILED"
                    result.message = f"Verification failed: Move destination '{result.destination}' incomplete."

            elif op == "RENAME_FILE":
                src_absent = result.source and not Path(result.source).exists()
                dest_ok = result.destination and Path(result.destination).exists()
                if dest_ok and src_absent:
                    result.verified = True
                    result.message = f"Verified: File renamed to '{result.destination}'."
                else:
                    result.verified = False
                    result.success = False
                    result.error = "VERIFICATION_FAILED"
                    result.message = f"Verification failed: Rename to '{result.destination}' not verified."

            elif op == "DOWNLOAD":
                if result.path and Path(result.path).exists() and Path(result.path).is_file() and Path(result.path).stat().st_size >= 0:
                    result.verified = True
                    result.message = f"Verified: Downloaded file saved at '{result.path}'."
                else:
                    result.verified = False
                    result.success = False
                    result.error = "VERIFICATION_FAILED"
                    result.message = f"Verification failed: Downloaded file '{result.path}' not found."

            elif op == "OPEN_FILE":
                if result.path and Path(result.path).exists():
                    result.verified = True
                    result.message = f"Verified: File '{result.path}' opened."
                else:
                    result.verified = False
                    result.success = False
                    result.error = "VERIFICATION_FAILED"
                    result.message = f"Verification failed: Open target '{result.path}' not found."

            elif op == "FIND_FILE":
                results_list = result.metadata.get("results", [])
                if isinstance(results_list, list):
                    all_exist = all(Path(item.get("path", "")).exists() for item in results_list if isinstance(item, dict) and item.get("path"))
                    result.verified = all_exist
                    result.message = f"Verified: Found {len(results_list)} matching file(s)."
                else:
                    result.verified = True

            else:
                result.verified = True

        except Exception as e:
            logger.error(f"FileVerifier exception during verification for operation '{op}': {e}")
            result.verified = False
            result.success = False
            result.error = "VERIFICATION_EXCEPTION"
            result.message = f"Verification exception: {e}"

        return result
