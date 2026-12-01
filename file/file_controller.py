"""
FileController Implementation for Part 22 — JARVIS Controlled File, Folder & Download Automation.
Provides controlled filesystem operations (folder creation, file creation, find, open, rename, move, copy, download, upload).
STRICT SAFETY ENFORCEMENT — NO UNRESTRICTED PATH ACCESS, SUBPROCESS, OS.SYSTEM, EVAL, OR EXEC.
"""

import logging
import os
import shutil
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from file.file_definition import FileDefinition
from file.file_policy import FilePolicy
from file.file_result import FileResult
from file.file_verifier import FileVerifier
from utils.config_loader import load_config

logger = logging.getLogger("MultimodalControl")


class FileController:
    """
    Controlled filesystem execution engine operating strictly within policy-approved workspace roots.
    """

    def __init__(
        self,
        policy: Optional[FilePolicy] = None,
        config: Optional[Dict[str, Any]] = None,
        verifier: Optional[FileVerifier] = None,
    ) -> None:
        """
        Initialize FileController.
        """
        if config is None:
            full_config = load_config()
            config = full_config.get("file", {})

        self.policy: FilePolicy = policy or FilePolicy(config=config)
        self.verifier: FileVerifier = verifier or FileVerifier(policy=self.policy)

        self.enabled: bool = bool(config.get("enabled", True))
        self.real_actions_enabled: bool = bool(config.get("real_actions_enabled", False))

        logger.info(
            f"FileController initialized | enabled={self.enabled}, "
            f"real_actions_enabled={self.real_actions_enabled}"
        )

    def create_folder(
        self,
        folder_name: str,
        parent_path: Optional[Union[str, Path]] = None,
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Creates a new folder inside an allowed workspace root.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return FileResult(
                success=False,
                operation="CREATE_FOLDER",
                message="FileController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        name_valid, err_name = self.policy.is_filename_valid(folder_name)
        if not name_valid:
            return FileResult(
                success=False,
                operation="CREATE_FOLDER",
                message=err_name or "Invalid folder name.",
                executed=False,
                error="INVALID_FOLDER_NAME",
                timestamp=now,
            )

        target_base = Path(parent_path) if parent_path else self.policy.allowed_roots[0]
        full_target = target_base / folder_name.strip()

        path_valid, res_path, err_path = self.policy.is_path_allowed(full_target)
        if not path_valid or not res_path:
            return FileResult(
                success=False,
                operation="CREATE_FOLDER",
                message=err_path or "Target path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl CREATE_FOLDER simulated: '{res_path}'")
            return FileResult(
                success=True,
                operation="CREATE_FOLDER",
                path=str(res_path),
                destination=str(res_path),
                message=f"Would create folder: '{res_path}' (simulated).",
                executed=True,
                verified=True,
                timestamp=now,
            )

        try:
            res_path.mkdir(parents=True, exist_ok=True)
            res = FileResult(
                success=True,
                operation="CREATE_FOLDER",
                path=str(res_path),
                destination=str(res_path),
                message=f"Successfully created folder: '{res_path}'.",
                executed=True,
                timestamp=now,
            )
            return self.verifier.verify(res)
        except Exception as e:
            logger.error(f"FileControl CREATE_FOLDER error: {e}")
            return FileResult(
                success=False,
                operation="CREATE_FOLDER",
                message=f"Failed to create folder: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def create_file(
        self,
        file_name: str,
        content: Optional[str] = None,
        destination_dir: Optional[Union[str, Path]] = None,
        overwrite: bool = False,
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Creates a new safe file inside an allowed workspace root.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return FileResult(
                success=False,
                operation="CREATE_FILE",
                message="FileController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        name_valid, err_name = self.policy.is_filename_valid(file_name)
        if not name_valid:
            return FileResult(
                success=False,
                operation="CREATE_FILE",
                message=err_name or "Invalid filename.",
                executed=False,
                error="INVALID_FILENAME",
                timestamp=now,
            )

        if self.policy.is_extension_dangerous(file_name):
            logger.warning(f"FileControl CREATE_FILE blocked: Dangerous extension in '{file_name}'.")
            return FileResult(
                success=False,
                operation="CREATE_FILE",
                message=f"DANGEROUS_FILE_EXTENSION: Extension for '{file_name}' is restricted by security policy.",
                executed=False,
                error="DANGEROUS_EXTENSION",
                timestamp=now,
            )

        target_base = Path(destination_dir) if destination_dir else self.policy.allowed_roots[0]
        full_target = target_base / file_name.strip()

        path_valid, res_path, err_path = self.policy.is_path_allowed(full_target)
        if not path_valid or not res_path:
            return FileResult(
                success=False,
                operation="CREATE_FILE",
                message=err_path or "Target path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl CREATE_FILE simulated: '{res_path}'")
            return FileResult(
                success=True,
                operation="CREATE_FILE",
                path=str(res_path),
                destination=str(res_path),
                message=f"Would create file: '{res_path}' (simulated).",
                executed=True,
                verified=True,
                timestamp=now,
            )

        if res_path.exists() and not overwrite and not self.policy.overwrite_existing:
            return FileResult(
                success=False,
                operation="CREATE_FILE",
                path=str(res_path),
                message=f"FILE_EXISTS_CONFLICT: File '{res_path}' already exists and overwrite is False.",
                executed=False,
                error="FILE_EXISTS_CONFLICT",
                timestamp=now,
            )

        try:
            res_path.parent.mkdir(parents=True, exist_ok=True)
            text_to_write = content or ""
            res_path.write_text(text_to_write, encoding="utf-8")
            res = FileResult(
                success=True,
                operation="CREATE_FILE",
                path=str(res_path),
                destination=str(res_path),
                message=f"Successfully created file: '{res_path}'.",
                executed=True,
                timestamp=now,
            )
            return self.verifier.verify(res)
        except Exception as e:
            logger.error(f"FileControl CREATE_FILE error: {e}")
            return FileResult(
                success=False,
                operation="CREATE_FILE",
                message=f"Failed to create file: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def find_file(
        self,
        query: str,
        search_root: Optional[Union[str, Path]] = None,
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Searches recursively for files matching query strictly within allowed workspace roots.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return FileResult(
                success=False,
                operation="FIND_FILE",
                message="FileController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        if not query or not isinstance(query, str) or not query.strip():
            return FileResult(
                success=False,
                operation="FIND_FILE",
                message="Search query parameter is missing or empty.",
                executed=False,
                error="MISSING_QUERY",
                timestamp=now,
            )

        clean_query = query.strip().lower()

        roots_to_search: List[Path] = []
        if search_root:
            valid, res_root, err = self.policy.is_path_allowed(search_root)
            if not valid or not res_root:
                return FileResult(
                    success=False,
                    operation="FIND_FILE",
                    message=err or "Invalid search root path.",
                    executed=False,
                    error="PATH_POLICY_VIOLATION",
                    timestamp=now,
                )
            roots_to_search = [res_root]
        else:
            roots_to_search = list(self.policy.allowed_roots)

        results: List[Dict[str, Any]] = []

        for root in roots_to_search:
            if not root.exists():
                continue
            try:
                depth_limit = self.policy.max_search_depth
                for dirpath, dirnames, filenames in os.walk(root):
                    rel_path = Path(dirpath).relative_to(root)
                    if len(rel_path.parts) > depth_limit:
                        dirnames.clear()
                        continue

                    for fname in filenames:
                        if clean_query in fname.lower() or fname.lower().endswith(clean_query):
                            full_p = Path(dirpath) / fname
                            results.append({
                                "name": fname,
                                "path": str(full_p),
                                "type": "file",
                            })
                            if len(results) >= self.policy.max_search_results:
                                break
                    if len(results) >= self.policy.max_search_results:
                        break
            except Exception as e:
                logger.warning(f"Error scanning root '{root}' during find_file: {e}")

        matched_count = len(results)
        msg = f"Found {matched_count} matching item(s) for '{clean_query}'." if matched_count > 0 else f"No files found matching '{clean_query}'."

        res = FileResult(
            success=True,
            operation="FIND_FILE",
            message=msg,
            executed=True,
            verified=True,
            timestamp=now,
            metadata={"query": clean_query, "count": matched_count, "results": results},
        )
        return res

    def open_file(
        self,
        file_target: Union[str, Path],
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Opens a target file safely inside allowed workspace roots.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return FileResult(
                success=False,
                operation="OPEN_FILE",
                message="FileController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        # Allow simple filename or full path
        target_path_input = Path(file_target)
        if not target_path_input.is_absolute():
            target_path_input = self.policy.allowed_roots[0] / file_target

        path_valid, res_path, err_path = self.policy.is_path_allowed(target_path_input)
        if not path_valid or not res_path:
            return FileResult(
                success=False,
                operation="OPEN_FILE",
                message=err_path or "Target path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if self.policy.is_extension_dangerous(res_path.name):
            logger.warning(f"FileControl OPEN_FILE blocked: Dangerous executable extension '{res_path.name}'.")
            return FileResult(
                success=False,
                operation="OPEN_FILE",
                path=str(res_path),
                message=f"DANGEROUS_FILE_EXTENSION: Opening executable files '{res_path.name}' is blocked by safety policy.",
                executed=False,
                error="DANGEROUS_EXTENSION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl OPEN_FILE simulated: '{res_path}'")
            return FileResult(
                success=True,
                operation="OPEN_FILE",
                path=str(res_path),
                message=f"Would open file: '{res_path}' (simulated).",
                executed=True,
                verified=True,
                timestamp=now,
            )

        if not res_path.exists():
            return FileResult(
                success=False,
                operation="OPEN_FILE",
                path=str(res_path),
                message=f"FILE_NOT_FOUND: File '{res_path}' does not exist on disk.",
                executed=False,
                error="FILE_NOT_FOUND",
                timestamp=now,
            )

        try:
            os.startfile(str(res_path))
            res = FileResult(
                success=True,
                operation="OPEN_FILE",
                path=str(res_path),
                message=f"Successfully opened file: '{res_path}'.",
                executed=True,
                timestamp=now,
            )
            return self.verifier.verify(res)
        except Exception as e:
            logger.error(f"FileControl OPEN_FILE error: {e}")
            return FileResult(
                success=False,
                operation="OPEN_FILE",
                message=f"Failed to open file: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def rename_file(
        self,
        source_path: Union[str, Path],
        new_name: str,
        overwrite: bool = False,
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Renames a file or folder within allowed workspace roots.
        """
        now = float(time_provider() if time_provider else time.time())

        src_input = Path(source_path)
        if not src_input.is_absolute():
            src_input = self.policy.allowed_roots[0] / source_path

        src_valid, res_src, err_src = self.policy.is_path_allowed(src_input)
        if not src_valid or not res_src:
            return FileResult(
                success=False,
                operation="RENAME_FILE",
                message=err_src or "Source path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        name_valid, err_name = self.policy.is_filename_valid(new_name)
        if not name_valid:
            return FileResult(
                success=False,
                operation="RENAME_FILE",
                message=err_name or "Invalid new filename.",
                executed=False,
                error="INVALID_FILENAME",
                timestamp=now,
            )

        target_dest = res_src.parent / new_name.strip()
        dest_valid, res_dest, err_dest = self.policy.is_path_allowed(target_dest)
        if not dest_valid or not res_dest:
            return FileResult(
                success=False,
                operation="RENAME_FILE",
                message=err_dest or "Destination path escapes allowed roots.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl RENAME_FILE simulated: '{res_src}' -> '{res_dest}'")
            return FileResult(
                success=True,
                operation="RENAME_FILE",
                source=str(res_src),
                destination=str(res_dest),
                path=str(res_dest),
                message=f"Would rename '{res_src.name}' to '{new_name}' (simulated).",
                executed=True,
                verified=True,
                timestamp=now,
            )

        if not res_src.exists():
            return FileResult(
                success=False,
                operation="RENAME_FILE",
                source=str(res_src),
                message=f"FILE_NOT_FOUND: Source file '{res_src}' does not exist.",
                executed=False,
                error="FILE_NOT_FOUND",
                timestamp=now,
            )

        if res_dest.exists() and not overwrite and not self.policy.overwrite_existing:
            return FileResult(
                success=False,
                operation="RENAME_FILE",
                source=str(res_src),
                destination=str(res_dest),
                message=f"FILE_EXISTS_CONFLICT: Destination '{res_dest}' already exists.",
                executed=False,
                error="FILE_EXISTS_CONFLICT",
                timestamp=now,
            )

        try:
            res_src.rename(res_dest)
            res = FileResult(
                success=True,
                operation="RENAME_FILE",
                source=str(res_src),
                destination=str(res_dest),
                path=str(res_dest),
                message=f"Successfully renamed '{res_src.name}' to '{new_name}'.",
                executed=True,
                timestamp=now,
            )
            return self.verifier.verify(res)
        except Exception as e:
            logger.error(f"FileControl RENAME_FILE error: {e}")
            return FileResult(
                success=False,
                operation="RENAME_FILE",
                source=str(res_src),
                destination=str(res_dest),
                message=f"Failed to rename file: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def move_file(
        self,
        source_path: Union[str, Path],
        destination_dir: Union[str, Path],
        overwrite: bool = False,
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Moves a file or folder into another allowed workspace root.
        """
        now = float(time_provider() if time_provider else time.time())

        src_input = Path(source_path)
        if not src_input.is_absolute():
            src_input = self.policy.allowed_roots[0] / source_path

        src_valid, res_src, err_src = self.policy.is_path_allowed(src_input)
        if not src_valid or not res_src:
            return FileResult(
                success=False,
                operation="MOVE_FILE",
                message=err_src or "Source path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        dest_input = Path(destination_dir)
        if not dest_input.is_absolute():
            dest_input = self.policy.allowed_roots[0] / destination_dir

        dest_dir_valid, res_dest_dir, err_dest = self.policy.is_path_allowed(dest_input)
        if not dest_dir_valid or not res_dest_dir:
            return FileResult(
                success=False,
                operation="MOVE_FILE",
                message=err_dest or "Destination directory is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        final_dest = res_dest_dir / res_src.name
        final_valid, res_final_dest, err_final = self.policy.is_path_allowed(final_dest)
        if not final_valid or not res_final_dest:
            return FileResult(
                success=False,
                operation="MOVE_FILE",
                message=err_final or "Final destination path escapes policy allowed roots.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl MOVE_FILE simulated: '{res_src}' -> '{res_final_dest}'")
            return FileResult(
                success=True,
                operation="MOVE_FILE",
                source=str(res_src),
                destination=str(res_final_dest),
                path=str(res_final_dest),
                message=f"Would move '{res_src.name}' to '{res_dest_dir}' (simulated).",
                executed=True,
                verified=True,
                timestamp=now,
            )

        if not res_src.exists():
            return FileResult(
                success=False,
                operation="MOVE_FILE",
                source=str(res_src),
                message=f"FILE_NOT_FOUND: Source '{res_src}' does not exist.",
                executed=False,
                error="FILE_NOT_FOUND",
                timestamp=now,
            )

        if res_final_dest.exists() and not overwrite and not self.policy.overwrite_existing:
            return FileResult(
                success=False,
                operation="MOVE_FILE",
                source=str(res_src),
                destination=str(res_final_dest),
                message=f"FILE_EXISTS_CONFLICT: Destination '{res_final_dest}' already exists.",
                executed=False,
                error="FILE_EXISTS_CONFLICT",
                timestamp=now,
            )

        try:
            res_dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(res_src), str(res_final_dest))
            res = FileResult(
                success=True,
                operation="MOVE_FILE",
                source=str(res_src),
                destination=str(res_final_dest),
                path=str(res_final_dest),
                message=f"Successfully moved '{res_src.name}' to '{res_dest_dir}'.",
                executed=True,
                timestamp=now,
            )
            return self.verifier.verify(res)
        except Exception as e:
            logger.error(f"FileControl MOVE_FILE error: {e}")
            return FileResult(
                success=False,
                operation="MOVE_FILE",
                source=str(res_src),
                destination=str(res_final_dest),
                message=f"Failed to move file: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def copy_file(
        self,
        source_path: Union[str, Path],
        destination_dir: Union[str, Path],
        overwrite: bool = False,
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Copies a file or folder into another allowed workspace root.
        """
        now = float(time_provider() if time_provider else time.time())

        src_input = Path(source_path)
        if not src_input.is_absolute():
            src_input = self.policy.allowed_roots[0] / source_path

        src_valid, res_src, err_src = self.policy.is_path_allowed(src_input)
        if not src_valid or not res_src:
            return FileResult(
                success=False,
                operation="COPY_FILE",
                message=err_src or "Source path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        dest_input = Path(destination_dir)
        if not dest_input.is_absolute():
            dest_input = self.policy.allowed_roots[0] / destination_dir

        dest_dir_valid, res_dest_dir, err_dest = self.policy.is_path_allowed(dest_input)
        if not dest_dir_valid or not res_dest_dir:
            return FileResult(
                success=False,
                operation="COPY_FILE",
                message=err_dest or "Destination directory is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        final_dest = res_dest_dir / res_src.name
        final_valid, res_final_dest, err_final = self.policy.is_path_allowed(final_dest)
        if not final_valid or not res_final_dest:
            return FileResult(
                success=False,
                operation="COPY_FILE",
                message=err_final or "Final destination path escapes policy allowed roots.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl COPY_FILE simulated: '{res_src}' -> '{res_final_dest}'")
            return FileResult(
                success=True,
                operation="COPY_FILE",
                source=str(res_src),
                destination=str(res_final_dest),
                path=str(res_final_dest),
                message=f"Would copy '{res_src.name}' to '{res_dest_dir}' (simulated).",
                executed=True,
                verified=True,
                timestamp=now,
            )

        if not res_src.exists():
            return FileResult(
                success=False,
                operation="COPY_FILE",
                source=str(res_src),
                message=f"FILE_NOT_FOUND: Source '{res_src}' does not exist.",
                executed=False,
                error="FILE_NOT_FOUND",
                timestamp=now,
            )

        if res_final_dest.exists() and not overwrite and not self.policy.overwrite_existing:
            return FileResult(
                success=False,
                operation="COPY_FILE",
                source=str(res_src),
                destination=str(res_final_dest),
                message=f"FILE_EXISTS_CONFLICT: Destination '{res_final_dest}' already exists.",
                executed=False,
                error="FILE_EXISTS_CONFLICT",
                timestamp=now,
            )

        try:
            res_dest_dir.mkdir(parents=True, exist_ok=True)
            if res_src.is_dir():
                shutil.copytree(str(res_src), str(res_final_dest), dirs_exist_ok=overwrite)
            else:
                shutil.copy2(str(res_src), str(res_final_dest))

            res = FileResult(
                success=True,
                operation="COPY_FILE",
                source=str(res_src),
                destination=str(res_final_dest),
                path=str(res_final_dest),
                message=f"Successfully copied '{res_src.name}' to '{res_dest_dir}'.",
                executed=True,
                timestamp=now,
            )
            return self.verifier.verify(res)
        except Exception as e:
            logger.error(f"FileControl COPY_FILE error: {e}")
            return FileResult(
                success=False,
                operation="COPY_FILE",
                source=str(res_src),
                destination=str(res_final_dest),
                message=f"Failed to copy file: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def download_file(
        self,
        url: str,
        destination_dir: Optional[Union[str, Path]] = None,
        filename: Optional[str] = None,
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Downloads a file safely from an HTTP/HTTPS URL into policy-allowed download directory.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return FileResult(
                success=False,
                operation="DOWNLOAD",
                message="FileController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        if not url or not isinstance(url, str) or not url.strip():
            return FileResult(
                success=False,
                operation="DOWNLOAD",
                message="Download URL is missing or empty.",
                executed=False,
                error="MISSING_URL",
                timestamp=now,
            )

        raw_url = url.strip()
        parsed_url = urllib.parse.urlparse(raw_url)
        scheme = parsed_url.scheme.lower() if parsed_url.scheme else ""

        if scheme not in ("http", "https"):
            logger.warning(f"FileControl DOWNLOAD blocked: Forbidden scheme '{scheme}'.")
            return FileResult(
                success=False,
                operation="DOWNLOAD",
                source=raw_url,
                message=f"FORBIDDEN_URL_SCHEME: Scheme '{scheme}' is not permitted for downloads.",
                executed=False,
                error="FORBIDDEN_URL_SCHEME",
                timestamp=now,
            )

        if filename and str(filename).strip():
            out_name = str(filename).strip()
        else:
            url_path = parsed_url.path
            out_name = Path(url_path).name if url_path and Path(url_path).name else "downloaded_file"

        name_valid, err_name = self.policy.is_filename_valid(out_name)
        if not name_valid:
            out_name = "downloaded_file"

        if self.policy.is_extension_dangerous(out_name):
            logger.warning(f"FileControl DOWNLOAD blocked: Dangerous extension in '{out_name}'.")
            return FileResult(
                success=False,
                operation="DOWNLOAD",
                source=raw_url,
                message=f"DANGEROUS_FILE_EXTENSION: Downloading executable extension '{out_name}' is blocked by policy.",
                executed=False,
                error="DANGEROUS_EXTENSION",
                timestamp=now,
            )

        target_dest_dir = Path(destination_dir) if destination_dir else self.policy.download_directory
        full_dest = target_dest_dir / out_name

        dest_valid, res_dest, err_dest = self.policy.is_path_allowed(full_dest)
        if not dest_valid or not res_dest:
            return FileResult(
                success=False,
                operation="DOWNLOAD",
                source=raw_url,
                message=err_dest or "Download destination escapes allowed workspace roots.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl DOWNLOAD simulated: '{raw_url}' -> '{res_dest}'")
            return FileResult(
                success=True,
                operation="DOWNLOAD",
                source=raw_url,
                destination=str(res_dest),
                path=str(res_dest),
                message=f"Would download '{raw_url}' to '{res_dest}' (simulated).",
                executed=True,
                verified=True,
                timestamp=now,
            )

        try:
            res_dest.parent.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(raw_url, headers={"User-Agent": "JARVIS/1.0"})
            with urllib.request.urlopen(req, timeout=self.policy.download_timeout_seconds) as response, open(res_dest, "wb") as out_file:
                shutil.copyfileobj(response, out_file)

            res = FileResult(
                success=True,
                operation="DOWNLOAD",
                source=raw_url,
                destination=str(res_dest),
                path=str(res_dest),
                message=f"Successfully downloaded '{out_name}' to '{res_dest.parent}'.",
                executed=True,
                timestamp=now,
            )
            return self.verifier.verify(res)
        except Exception as e:
            logger.error(f"FileControl DOWNLOAD error: {e}")
            return FileResult(
                success=False,
                operation="DOWNLOAD",
                source=raw_url,
                destination=str(res_dest),
                message=f"Download failed: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def upload_file(
        self,
        source_path: Union[str, Path],
        destination_target: Optional[str] = None,
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Validates and prepares a controlled file upload.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return FileResult(
                success=False,
                operation="UPLOAD",
                message="FileController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        src_input = Path(source_path)
        if not src_input.is_absolute():
            src_input = self.policy.allowed_roots[0] / source_path

        src_valid, res_src, err_src = self.policy.is_path_allowed(src_input)
        if not src_valid or not res_src:
            return FileResult(
                success=False,
                operation="UPLOAD",
                message=err_src or "Source file path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            dest = destination_target or "Approved Endpoint"
            logger.info(f"FileControl UPLOAD simulated: '{res_src}' -> '{dest}'")
            return FileResult(
                success=True,
                operation="UPLOAD",
                source=str(res_src),
                destination=dest,
                path=str(res_src),
                message=f"Prepared file '{res_src.name}' for upload to '{dest}' (simulated).",
                executed=True,
                verified=True,
                timestamp=now,
            )

        if not res_src.exists():
            return FileResult(
                success=False,
                operation="UPLOAD",
                source=str(res_src),
                message=f"FILE_NOT_FOUND: Source file '{res_src}' does not exist.",
                executed=False,
                error="FILE_NOT_FOUND",
                timestamp=now,
            )

        dest = destination_target or "Approved Endpoint"
        return FileResult(
            success=True,
            operation="UPLOAD",
            source=str(res_src),
            destination=dest,
            path=str(res_src),
            message=f"Prepared file '{res_src.name}' for upload to '{dest}'.",
            executed=True,
            verified=True,
            timestamp=now,
        )

    def delete_file(
        self,
        file_path: Union[str, Path],
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Deletes a file created by a transaction during rollback within policy allowed roots.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return FileResult(
                success=False,
                operation="DELETE_FILE",
                message="FileController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        target_input = Path(file_path)
        if not target_input.is_absolute():
            target_input = self.policy.allowed_roots[0] / file_path

        path_valid, res_path, err_path = self.policy.is_path_allowed(target_input)
        if not path_valid or not res_path:
            return FileResult(
                success=False,
                operation="DELETE_FILE",
                message=err_path or "Target file path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl DELETE_FILE simulated: '{res_path}'")
            return FileResult(
                success=True,
                operation="DELETE_FILE",
                path=str(res_path),
                message=f"Successfully deleted file (simulated): '{res_path}'.",
                executed=True,
                verified=True,
                timestamp=now,
            )

        if not res_path.exists():
            return FileResult(
                success=True,
                operation="DELETE_FILE",
                path=str(res_path),
                message=f"Target file '{res_path}' already absent.",
                executed=True,
                verified=True,
                timestamp=now,
            )

        try:
            if res_path.is_file() or res_path.is_symlink():
                res_path.unlink()
            elif res_path.is_dir():
                shutil.rmtree(res_path)
            return FileResult(
                success=True,
                operation="DELETE_FILE",
                path=str(res_path),
                message=f"Successfully deleted file: '{res_path}'.",
                executed=True,
                verified=True,
                timestamp=now,
            )
        except Exception as e:
            logger.error(f"FileControl DELETE_FILE error: {e}")
            return FileResult(
                success=False,
                operation="DELETE_FILE",
                message=f"Failed to delete file: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def delete_folder(
        self,
        folder_path: Union[str, Path],
        time_provider: Optional[Any] = None,
    ) -> FileResult:
        """
        Deletes a folder created by a transaction during rollback within policy allowed roots.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return FileResult(
                success=False,
                operation="DELETE_FOLDER",
                message="FileController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        target_input = Path(folder_path)
        if not target_input.is_absolute():
            target_input = self.policy.allowed_roots[0] / folder_path

        path_valid, res_path, err_path = self.policy.is_path_allowed(target_input)
        if not path_valid or not res_path:
            return FileResult(
                success=False,
                operation="DELETE_FOLDER",
                message=err_path or "Target folder path is not allowed by policy.",
                executed=False,
                error="PATH_POLICY_VIOLATION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            logger.info(f"FileControl DELETE_FOLDER simulated: '{res_path}'")
            return FileResult(
                success=True,
                operation="DELETE_FOLDER",
                path=str(res_path),
                message=f"Successfully deleted folder (simulated): '{res_path}'.",
                executed=True,
                verified=True,
                timestamp=now,
            )

        if not res_path.exists():
            return FileResult(
                success=True,
                operation="DELETE_FOLDER",
                path=str(res_path),
                message=f"Target folder '{res_path}' already absent.",
                executed=True,
                verified=True,
                timestamp=now,
            )

        try:
            if res_path.is_dir():
                shutil.rmtree(res_path)
            elif res_path.is_file() or res_path.is_symlink():
                res_path.unlink()
            return FileResult(
                success=True,
                operation="DELETE_FOLDER",
                path=str(res_path),
                message=f"Successfully deleted folder: '{res_path}'.",
                executed=True,
                verified=True,
                timestamp=now,
            )
        except Exception as e:
            logger.error(f"FileControl DELETE_FOLDER error: {e}")
            return FileResult(
                success=False,
                operation="DELETE_FOLDER",
                message=f"Failed to delete folder: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )
