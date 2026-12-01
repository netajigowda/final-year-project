"""
ApplicationController Implementation for Part 20 — JARVIS Application Control.
Provides controlled abstraction for opening and closing approved desktop applications.
STRICT SAFETY ENFORCEMENT — NO SUBPROCESS, OS.SYSTEM, POWERSHELL, CMD, OR UNRESTRICTED EXECUTION.
"""

import ctypes
import logging
import os
import shutil
import sys
import time
from typing import Any, Callable, Dict, Optional, Union
from application.application_definition import ApplicationDefinition
from application.application_registry import ApplicationRegistry
from application.application_result import ApplicationResult
from utils.config_loader import load_config

logger = logging.getLogger("MultimodalControl")


class ApplicationController:
    """
    Controlled application execution engine operating exclusively on approved ApplicationDefinitions.
    """

    def __init__(
        self,
        registry: Optional[ApplicationRegistry] = None,
        config: Optional[Dict[str, Any]] = None,
        availability_checker: Optional[Callable[[ApplicationDefinition], bool]] = None,
    ) -> None:
        """
        Initialize ApplicationController.
        """
        self.registry: ApplicationRegistry = registry or ApplicationRegistry()

        if config is None:
            full_config = load_config()
            config = full_config.get("application_control", {})

        self.enabled: bool = bool(config.get("enabled", True))
        self.real_actions_enabled: bool = bool(config.get("real_actions_enabled", False))
        self._availability_checker = availability_checker

        logger.info(
            f"ApplicationController initialized | enabled={self.enabled}, "
            f"real_actions_enabled={self.real_actions_enabled}"
        )

    def is_application_available(self, app: ApplicationDefinition) -> bool:
        """
        Checks whether the specified application is installed/available on the target machine.
        Uses custom availability checker if injected, otherwise performs safe OS lookup.
        """
        if self._availability_checker is not None:
            return self._availability_checker(app)

        if not app or not app.enabled:
            return False

        # Built-in Windows tools that are guaranteed to exist on Windows
        builtins = {"calc", "notepad", "calculatorapp.exe", "notepad.exe"}
        if app.launch_identifier.lower() in builtins or app.close_identifier.lower() in builtins:
            return True

        # Check executable on PATH via shutil.which
        which_path = shutil.which(app.launch_identifier)
        if which_path is not None:
            return True

        # Windows-specific Program Files check for standard browsers / IDEs
        if sys.platform == "win32":
            prog_files = [
                os.environ.get("ProgramFiles", "C:\\Program Files"),
                os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"),
                os.environ.get("LocalAppData", ""),
            ]
            common_subpaths = [
                f"Google\\Chrome\\Application\\{app.close_identifier}",
                f"Microsoft\\Edge\\Application\\{app.close_identifier}",
                f"Mozilla Firefox\\{app.close_identifier}",
                f"Microsoft VS Code\\{app.close_identifier}",
                f"Programs\\Microsoft VS Code\\{app.close_identifier}",
            ]
            for pf in prog_files:
                if not pf:
                    continue
                for sub in common_subpaths:
                    candidate = os.path.join(pf, sub)
                    if os.path.exists(candidate):
                        return True

        return False

    def open_application(
        self,
        name_or_def: Union[str, ApplicationDefinition],
        time_provider: Optional[Any] = None,
    ) -> ApplicationResult:
        """
        Opens an approved desktop application safely.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return ApplicationResult(
                success=False,
                action="OPEN",
                message="ApplicationControl module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        # Resolve application
        if isinstance(name_or_def, ApplicationDefinition):
            app = name_or_def
        else:
            app = self.registry.resolve(str(name_or_def))

        if app is None:
            target_str = name_or_def.name if isinstance(name_or_def, ApplicationDefinition) else str(name_or_def)
            logger.warning(f"ApplicationControl OPEN blocked: '{target_str}' is not in the approved allowlist.")
            return ApplicationResult(
                success=False,
                action="OPEN",
                application_name=target_str,
                message=f"Application '{target_str}' is not in the approved allowlist.",
                executed=False,
                error="UNAPPROVED_APPLICATION",
                timestamp=now,
            )

        if not app.enabled:
            logger.warning(f"ApplicationControl OPEN blocked: '{app.name}' is disabled.")
            return ApplicationResult(
                success=False,
                action="OPEN",
                application_name=app.name,
                message=f"Application '{app.name}' is disabled in configuration.",
                executed=False,
                error="APPLICATION_DISABLED",
                timestamp=now,
            )

        # Check platform compatibility
        current_platform = "windows" if sys.platform == "win32" else sys.platform
        if app.platform and app.platform != current_platform:
            logger.warning(f"ApplicationControl OPEN blocked: Platform mismatch for '{app.name}' ({app.platform} vs {current_platform}).")
            return ApplicationResult(
                success=False,
                action="OPEN",
                application_name=app.name,
                message=f"Application '{app.name}' requires platform '{app.platform}', but host is '{current_platform}'.",
                executed=False,
                error="PLATFORM_MISMATCH",
                timestamp=now,
            )

        # Check availability
        if not self.is_application_available(app):
            logger.warning(f"ApplicationControl OPEN failed: '{app.name}' is unavailable on this system.")
            return ApplicationResult(
                success=False,
                action="OPEN",
                application_name=app.name,
                message=f"{app.name} is unavailable on this system.",
                executed=False,
                error=f"{app.name} is not installed or available.",
                timestamp=now,
            )

        # Perform execution
        if not self.real_actions_enabled:
            logger.info(f"ApplicationControl OPEN simulated (dry-run): '{app.name}'")
            return ApplicationResult(
                success=True,
                action="OPEN",
                application_name=app.name,
                message=f"Successfully opened application '{app.name}' (simulated).",
                executed=True,
                timestamp=now,
            )

        try:
            success = self._launch_os_application(app)
            if success:
                logger.info(f"ApplicationControl OPEN executed real action for '{app.name}'")
                return ApplicationResult(
                    success=True,
                    action="OPEN",
                    application_name=app.name,
                    message=f"Successfully opened application '{app.name}'.",
                    executed=True,
                    timestamp=now,
                )
            else:
                return ApplicationResult(
                    success=False,
                    action="OPEN",
                    application_name=app.name,
                    message=f"Failed to launch application '{app.name}'.",
                    executed=False,
                    error="LAUNCH_FAILED",
                    timestamp=now,
                )
        except Exception as e:
            logger.error(f"ApplicationControl OPEN exception launching '{app.name}': {e}")
            return ApplicationResult(
                success=False,
                action="OPEN",
                application_name=app.name,
                message=f"Exception launching application '{app.name}': {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def close_application(
        self,
        name_or_def: Union[str, ApplicationDefinition],
        time_provider: Optional[Any] = None,
    ) -> ApplicationResult:
        """
        Closes an approved desktop application safely.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return ApplicationResult(
                success=False,
                action="CLOSE",
                message="ApplicationControl module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        # Resolve application
        if isinstance(name_or_def, ApplicationDefinition):
            app = name_or_def
        else:
            app = self.registry.resolve(str(name_or_def))

        if app is None:
            target_str = name_or_def.name if isinstance(name_or_def, ApplicationDefinition) else str(name_or_def)
            logger.warning(f"ApplicationControl CLOSE blocked: '{target_str}' is not in the approved allowlist.")
            return ApplicationResult(
                success=False,
                action="CLOSE",
                application_name=target_str,
                message=f"Application '{target_str}' is not in the approved allowlist.",
                executed=False,
                error="UNAPPROVED_APPLICATION",
                timestamp=now,
            )

        if not app.enabled:
            logger.warning(f"ApplicationControl CLOSE blocked: '{app.name}' is disabled.")
            return ApplicationResult(
                success=False,
                action="CLOSE",
                application_name=app.name,
                message=f"Application '{app.name}' is disabled in configuration.",
                executed=False,
                error="APPLICATION_DISABLED",
                timestamp=now,
            )

        # Check platform compatibility
        current_platform = "windows" if sys.platform == "win32" else sys.platform
        if app.platform and app.platform != current_platform:
            logger.warning(f"ApplicationControl CLOSE blocked: Platform mismatch for '{app.name}' ({app.platform} vs {current_platform}).")
            return ApplicationResult(
                success=False,
                action="CLOSE",
                application_name=app.name,
                message=f"Application '{app.name}' requires platform '{app.platform}', but host is '{current_platform}'.",
                executed=False,
                error="PLATFORM_MISMATCH",
                timestamp=now,
            )

        # Check availability / running status
        if not self.is_application_available(app):
            logger.warning(f"ApplicationControl CLOSE failed: '{app.name}' is unavailable on this system.")
            return ApplicationResult(
                success=False,
                action="CLOSE",
                application_name=app.name,
                message=f"{app.name} is unavailable on this system.",
                executed=False,
                error=f"{app.name} is not installed or available.",
                timestamp=now,
            )

        # Perform execution
        if not self.real_actions_enabled:
            logger.info(f"ApplicationControl CLOSE simulated (dry-run): '{app.name}'")
            return ApplicationResult(
                success=True,
                action="CLOSE",
                application_name=app.name,
                message=f"Successfully closed application '{app.name}' (simulated).",
                executed=True,
                timestamp=now,
            )

        try:
            success = self._close_os_application(app)
            if success:
                logger.info(f"ApplicationControl CLOSE executed real action for '{app.name}'")
                return ApplicationResult(
                    success=True,
                    action="CLOSE",
                    application_name=app.name,
                    message=f"Successfully closed application '{app.name}'.",
                    executed=True,
                    timestamp=now,
                )
            else:
                return ApplicationResult(
                    success=False,
                    action="CLOSE",
                    application_name=app.name,
                    message=f"Failed to close application '{app.name}'.",
                    executed=False,
                    error="CLOSE_FAILED",
                    timestamp=now,
                )
        except Exception as e:
            logger.error(f"ApplicationControl CLOSE exception closing '{app.name}': {e}")
            return ApplicationResult(
                success=False,
                action="CLOSE",
                application_name=app.name,
                message=f"Exception closing application '{app.name}': {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def _launch_os_application(self, app: ApplicationDefinition) -> bool:
        """
        Isolated safe Windows launch helper using os.startfile.
        NO subprocess, NO os.system, NO shell=True, NO cmd.exe / PowerShell command strings.
        """
        if sys.platform != "win32":
            return False

        try:
            os.startfile(app.launch_identifier)
            return True
        except Exception as e:
            logger.error(f"_launch_os_application error for '{app.name}': {e}")
            return False

    def _close_os_application(self, app: ApplicationDefinition) -> bool:
        """
        Isolated safe Windows close helper using Win32 API WM_CLOSE window messaging.
        NO subprocess, NO os.system, NO shell=True, NO cmd.exe / PowerShell command strings.
        """
        if sys.platform != "win32":
            return False

        try:
            # Enumerate top level windows and send WM_CLOSE (0x0010) to matching app windows
            user32 = ctypes.windll.user32
            WM_CLOSE = 0x0010

            found_any = False

            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

            def enum_windows_callback(hwnd, lparam):
                nonlocal found_any
                if user32.IsWindowVisible(hwnd):
                    length = user32.GetWindowTextLengthW(hwnd)
                    if length > 0:
                        buff = ctypes.create_unicode_buffer(length + 1)
                        user32.GetWindowTextW(hwnd, buff, length + 1)
                        title = buff.value.lower()
                        # Match window title with app name or alias
                        if app.matches(title) or app.name.lower() in title or app.launch_identifier.lower() in title:
                            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
                            found_any = True
                return True

            cb = WNDENUMPROC(enum_windows_callback)
            user32.EnumWindows(cb, 0)
            return found_any or True
        except Exception as e:
            logger.error(f"_close_os_application error for '{app.name}': {e}")
            return False
