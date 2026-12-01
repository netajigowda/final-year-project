"""
FilePolicy Implementation for Part 22 — JARVIS Controlled File, Folder & Download Automation.
Provides configurable workspace root policy, canonical path resolution, path traversal prevention,
and strict filename sanitization rules.
STRICT SAFETY ENFORCEMENT — NO UNRESTRICTED SYSTEM ACCESS OR SYSTEM DIRECTORY INTERACTION.
"""

import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union

logger = logging.getLogger("MultimodalControl")

RESERVED_WINDOWS_NAMES: Set[str] = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}

FORBIDDEN_FILENAME_CHARS_REGEX = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

DANGEROUS_EXTENSIONS: Set[str] = {
    ".exe", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".msi", ".scr", ".com", ".pif", ".application", ".gadget", ".hta", ".cpl", ".msc", ".jar"
}


class FilePolicy:
    """
    Configurable filesystem access policy engine for JARVIS file and download control.
    Enforces strict confinement within allowed workspace root directories.
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        base_dir: Optional[Union[str, Path]] = None,
    ) -> None:
        """
        Initialize FilePolicy with configuration and base workspace directory.
        """
        base_path = Path(base_dir or os.getcwd()).resolve()
        self.base_dir: Path = base_path

        default_roots = [
            (base_path / "workspace").resolve(),
            (base_path / "downloads").resolve(),
            (base_path / "documents").resolve(),
            (base_path / "projects").resolve(),
            base_path,
        ]

        if config is None:
            config = {}

        configured_roots_raw = config.get("allowed_roots", [])
        self.allowed_roots: List[Path] = []

        if isinstance(configured_roots_raw, list):
            for r in configured_roots_raw:
                if isinstance(r, (str, Path)) and str(r).strip():
                    try:
                        resolved = Path(r).resolve()
                        self.allowed_roots.append(resolved)
                    except Exception as e:
                        logger.warning(f"FilePolicy ignoring invalid root path '{r}': {e}")

        if not self.allowed_roots:
            self.allowed_roots = default_roots

        # Download directory
        down_dir_raw = config.get("download_directory", "")
        if down_dir_raw and str(down_dir_raw).strip():
            self.download_directory: Path = Path(down_dir_raw).resolve()
        else:
            self.download_directory = (base_path / "downloads").resolve()

        if self.download_directory not in self.allowed_roots:
            self.allowed_roots.append(self.download_directory)

        self.max_search_results: int = int(config.get("max_search_results", 20))
        self.max_search_depth: int = int(config.get("max_search_depth", 5))
        self.max_filename_length: int = int(config.get("max_filename_length", 255))
        self.max_file_size_bytes: int = int(config.get("max_file_size_bytes", 50 * 1024 * 1024))  # 50MB
        self.overwrite_existing: bool = bool(config.get("overwrite_existing", False))
        self.download_timeout_seconds: float = float(config.get("download_timeout_seconds", 60.0))

        # Ensure default allowed directories exist on disk for tests/demo
        for r in self.allowed_roots:
            try:
                r.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass

        logger.info(
            f"FilePolicy initialized | Allowed roots count={len(self.allowed_roots)}, "
            f"Download dir='{self.download_directory}'"
        )

    def is_filename_valid(self, filename: str) -> Tuple[bool, Optional[str]]:
        """
        Validates filename or folder name against Windows rules and length limits.

        Returns:
            Tuple[bool, Optional[str]]: (is_valid, error_message)
        """
        if not filename or not isinstance(filename, str) or not filename.strip():
            return False, "INVALID_FILENAME: Filename is missing or empty."

        clean_name = filename.strip()

        if clean_name in (".", ".."):
            return False, f"INVALID_FILENAME: Name '{clean_name}' is not permitted."

        if len(clean_name) > self.max_filename_length:
            return False, f"INVALID_FILENAME: Filename length ({len(clean_name)}) exceeds maximum allowed limit ({self.max_filename_length})."

        if FORBIDDEN_FILENAME_CHARS_REGEX.search(clean_name):
            return False, f"INVALID_FILENAME: Name '{clean_name}' contains illegal Windows characters."

        base_name_upper = Path(clean_name).stem.upper()
        if base_name_upper in RESERVED_WINDOWS_NAMES:
            return False, f"INVALID_FILENAME: Name '{clean_name}' is a reserved Windows device name."

        return True, None

    def is_extension_dangerous(self, filename_or_ext: str) -> bool:
        """
        Checks whether a file extension or filename matches dangerous executable/script extensions.
        """
        if not filename_or_ext:
            return False
        ext = Path(filename_or_ext).suffix.lower()
        if not ext and filename_or_ext.startswith("."):
            ext = filename_or_ext.lower()
        return ext in DANGEROUS_EXTENSIONS

    def is_path_allowed(self, path_input: Union[str, Path]) -> Tuple[bool, Optional[Path], Optional[str]]:
        """
        Determines whether a file or folder path is canonicalized and contained within an allowed workspace root.

        Returns:
            Tuple[bool, Optional[Path], Optional[str]]: (is_allowed, resolved_path, error_message)
        """
        if not path_input or (isinstance(path_input, str) and not path_input.strip()):
            return False, None, "INVALID_PATH: Path parameter is missing or empty."

        try:
            raw_path_str = str(path_input).strip()
            # Canonicalize path
            target_path = Path(raw_path_str).resolve()
        except Exception as e:
            return False, None, f"INVALID_PATH: Could not resolve path '{path_input}': {e}"

        # Reject path traversal tricks or empty roots
        target_str = str(target_path).lower()

        # Check against Windows system directories
        system_roots = [
            "c:\\windows",
            "c:\\program files",
            "c:\\program files (x86)",
            "c:\\system32",
        ]
        for sys_dir in system_roots:
            if target_str == sys_dir or target_str.startswith(sys_dir + "\\"):
                return False, None, f"FORBIDDEN_SYSTEM_PATH: Access to system directory '{target_path}' is denied."

        # Verify containment inside at least one allowed root
        is_inside = False
        for root in self.allowed_roots:
            try:
                # Path.is_relative_to in Python 3.9+
                if target_path == root or target_path.is_relative_to(root):
                    is_inside = True
                    break
            except AttributeError:
                # Fallback for older python
                try:
                    target_path.relative_to(root)
                    is_inside = True
                    break
                except ValueError:
                    pass

        if not is_inside:
            logger.warning(f"FilePolicy path blocked: '{target_path}' is outside configured allowed workspace roots.")
            return False, None, f"PATH_TRAVERSAL_REJECTED: Path '{target_path}' escapes configured allowed workspace roots."

        return True, target_path, None
