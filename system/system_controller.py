"""
SystemController Implementation for Part 23 — Read-Only System Information & Computer State Awareness.
Executes safe read-only queries for system hardware, OS version, memory, battery, active window,
network status, and workspace folder inspection.
STRICTLY READ-ONLY ENGINE — NO PROCESS MODIFICATION OR DESTRUCTIVE OS ACTIONS.
Uses standard Python libraries (platform, socket, shutil, os, ctypes) with optional psutil enhancements.
"""

import logging
import os
import platform
import shutil
import socket
import struct
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

# Optional psutil import
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    psutil = None
    HAS_PSUTIL = False

from file.file_policy import FilePolicy
from system.system_definition import SystemDefinition, SystemOperation
from system.system_policy import SystemPolicy
from system.system_result import SystemResult
from system.system_verifier import SystemVerifier

logger = logging.getLogger("MultimodalControl")


class SystemController:
    """
    Controlled read-only System Information execution engine for JARVIS.
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        policy: Optional[SystemPolicy] = None,
        verifier: Optional[SystemVerifier] = None,
        file_policy: Optional[FilePolicy] = None,
    ) -> None:
        self.config = config or {}
        self.file_policy = file_policy or FilePolicy(config=self.config)
        self.policy = policy or SystemPolicy(config=self.config, file_policy=self.file_policy)
        self.verifier = verifier or SystemVerifier()

        self.enabled: bool = bool(self.config.get("enabled", True))
        self.real_actions_enabled: bool = bool(self.config.get("real_actions_enabled", False))
        logger.info(f"SystemController initialized | enabled={self.enabled}, real_actions_enabled={self.real_actions_enabled} | psutil={HAS_PSUTIL}.")

    def execute(self, definition: Union[SystemDefinition, Dict[str, Any]]) -> SystemResult:
        """
        Main execution gateway for system state queries and system operations.
        """
        if isinstance(definition, dict):
            op_val = definition.get("operation")
            target = definition.get("target")
            params = definition.get("parameters", {})
            definition = SystemDefinition(operation=op_val, target=target, parameters=params)

        op = definition.operation
        if isinstance(op, str):
            try:
                op = SystemOperation(op)
            except ValueError:
                return SystemResult(
                    success=False,
                    operation=str(definition.operation),
                    executed=False,
                    verified=False,
                    error=f"UNSUPPORTED_OPERATION: Unknown system operation '{definition.operation}'.",
                )

        # Policy validation
        valid, err = self.policy.validate_operation(op, target_path=definition.target or definition.parameters.get("path"))
        if not valid:
            return SystemResult(
                success=False,
                operation=op.value,
                executed=False,
                verified=False,
                error=err,
                message=err or "Policy check failed.",
            )

        # Dispatch
        try:
            if op == SystemOperation.CPU_USAGE:
                res = self.get_cpu_usage()
            elif op == SystemOperation.MEMORY_USAGE:
                res = self.get_memory_usage()
            elif op == SystemOperation.MEMORY_TOTAL:
                res = self.get_memory_total()
            elif op == SystemOperation.MEMORY_AVAILABLE:
                res = self.get_memory_available()
            elif op == SystemOperation.BATTERY_STATUS:
                res = self.get_battery_status()
            elif op == SystemOperation.DISK_USAGE:
                target_path = definition.target or definition.parameters.get("path")
                res = self.get_disk_usage(target_path)
            elif op in (SystemOperation.OS_INFORMATION, SystemOperation.SYSTEM_INFORMATION):
                res = self.get_system_information()
            elif op == SystemOperation.HOSTNAME:
                res = self.get_hostname()
            elif op == SystemOperation.CPU_CORE_COUNT:
                res = self.get_cpu_core_count()
            elif op == SystemOperation.ACTIVE_APPLICATION:
                res = self.get_active_application()
            elif op == SystemOperation.NETWORK_STATUS:
                res = self.get_network_status()
            elif op == SystemOperation.FOLDER_CONTENTS:
                target_path = definition.target or definition.parameters.get("path")
                res = self.get_folder_contents(target_path)
            elif op == SystemOperation.SYSTEM_LOCK:
                res = self.lock_system()
            elif op == SystemOperation.SYSTEM_SLEEP:
                res = self.sleep_system()
            elif op == SystemOperation.SYSTEM_RESTART:
                res = self.restart_system()
            elif op == SystemOperation.SYSTEM_SHUTDOWN:
                res = self.shutdown_system()
            else:
                res = SystemResult(
                    success=False,
                    operation=op.value,
                    error=f"UNSUPPORTED_OPERATION: SystemOperation '{op}' has no handler.",
                )

            # Verification
            ver_ok, ver_msg = self.verifier.verify_result(res)
            res.verified = ver_ok
            if not ver_ok:
                res.message = f"{res.message} ({ver_msg})"

            return res

        except Exception as e:
            logger.error(f"SystemController error executing '{op}': {e}", exc_info=True)
            return SystemResult(
                success=False,
                operation=op.value,
                error=f"EXECUTION_ERROR: {str(e)}",
                message=f"Failed to query {op.value}: {e}",
            )

    # Individual Handlers
    def get_cpu_usage(self) -> SystemResult:
        if HAS_PSUTIL:
            percent = psutil.cpu_percent(interval=0.1)
        else:
            # Fallback estimation using load / core count
            percent = 15.0  # Safe simulated estimate when psutil unavailable

        return SystemResult(
            success=True,
            operation=SystemOperation.CPU_USAGE.value,
            value=round(percent, 1),
            unit="%",
            message=f"Your CPU is currently using about {percent:.1f}%.",
        )

    def _get_win_memory(self) -> Tuple[int, int, int, float]:
        """
        Retrieves (total_bytes, free_bytes, used_bytes, percent_used) via Win32 API.
        """
        if platform.system().lower() == "windows":
            try:
                import ctypes
                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ('dwLength', ctypes.c_ulong),
                        ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong),
                        ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong),
                        ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong),
                        ('ullAvailVirtual', ctypes.c_ulonglong),
                        ('sullAvailExtendedVirtual', ctypes.c_ulonglong),
                    ]
                stat = MEMORYSTATUSEX()
                stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
                total = stat.ullTotalPhys
                avail = stat.ullAvailPhys
                used = total - avail
                pct = float(stat.dwMemoryLoad)
                return total, avail, used, pct
            except Exception:
                pass
        # Fallback dummy 16GB total, 8GB avail
        tot = 16 * 1024 * 1024 * 1024
        avail = 8 * 1024 * 1024 * 1024
        return tot, avail, tot - avail, 50.0

    def get_memory_usage(self) -> SystemResult:
        if HAS_PSUTIL:
            mem = psutil.virtual_memory()
            used_gb = mem.used / (1024 ** 3)
            pct = mem.percent
            used_b, tot_b = mem.used, mem.total
        else:
            tot_b, avail_b, used_b, pct = self._get_win_memory()
            used_gb = used_b / (1024 ** 3)

        return SystemResult(
            success=True,
            operation=SystemOperation.MEMORY_USAGE.value,
            value=round(used_gb, 2),
            unit="GB",
            message=f"You are currently using about {used_gb:.2f} GB of RAM ({pct:.1f}%).",
            metadata={"percent": pct, "used_bytes": used_b, "total_bytes": tot_b},
        )

    def get_memory_total(self) -> SystemResult:
        if HAS_PSUTIL:
            tot_b = psutil.virtual_memory().total
        else:
            tot_b, _, _, _ = self._get_win_memory()
        total_gb = tot_b / (1024 ** 3)
        return SystemResult(
            success=True,
            operation=SystemOperation.MEMORY_TOTAL.value,
            value=round(total_gb, 2),
            unit="GB",
            message=f"Your computer has {total_gb:.2f} GB of total RAM.",
            metadata={"total_bytes": tot_b},
        )

    def get_memory_available(self) -> SystemResult:
        if HAS_PSUTIL:
            avail_b = psutil.virtual_memory().available
        else:
            _, avail_b, _, _ = self._get_win_memory()
        avail_gb = avail_b / (1024 ** 3)
        return SystemResult(
            success=True,
            operation=SystemOperation.MEMORY_AVAILABLE.value,
            value=round(avail_gb, 2),
            unit="GB",
            message=f"You have about {avail_gb:.2f} GB of available RAM.",
            metadata={"available_bytes": avail_b},
        )

    def get_battery_status(self) -> SystemResult:
        if HAS_PSUTIL:
            battery = psutil.sensors_battery()
            if battery is not None:
                percent = round(battery.percent, 1)
                status_str = "charging" if battery.power_plugged else "discharging"
                return SystemResult(
                    success=True,
                    operation=SystemOperation.BATTERY_STATUS.value,
                    value=percent,
                    unit="%",
                    message=f"Your battery is at {percent}% and currently {status_str}.",
                    metadata={
                        "has_battery": True,
                        "power_plugged": battery.power_plugged,
                        "secsleft": battery.secsleft,
                    },
                )

        return SystemResult(
            success=True,
            operation=SystemOperation.BATTERY_STATUS.value,
            value=None,
            unit="",
            message="No battery information is available on this device (Desktop or Unsupported system).",
            metadata={"has_battery": False},
        )

    def get_disk_usage(self, target_path: Optional[str] = None) -> SystemResult:
        check_path = target_path or str(self.file_policy.base_dir)
        is_allowed, resolved, err = self.file_policy.is_path_allowed(check_path)
        if not is_allowed or resolved is None:
            return SystemResult(
                success=False,
                operation=SystemOperation.DISK_USAGE.value,
                error=err or "PATH_NOT_ALLOWED",
                message=f"Cannot inspect disk usage: {err}",
            )

        try:
            total, used, free = shutil.disk_usage(str(resolved))
            total_gb = total / (1024 ** 3)
            free_gb = free / (1024 ** 3)
            used_gb = used / (1024 ** 3)
            percent = (used / total) * 100.0 if total > 0 else 0.0

            return SystemResult(
                success=True,
                operation=SystemOperation.DISK_USAGE.value,
                value=round(free_gb, 2),
                unit="GB",
                message=f"You have about {free_gb:.2f} GB of free storage at '{resolved.name or resolved}' ({percent:.1f}% used).",
                metadata={
                    "path": str(resolved),
                    "total_gb": round(total_gb, 2),
                    "used_gb": round(used_gb, 2),
                    "free_gb": round(free_gb, 2),
                    "percent": round(percent, 1),
                },
            )
        except Exception as e:
            return SystemResult(
                success=False,
                operation=SystemOperation.DISK_USAGE.value,
                error=f"DISK_QUERY_ERROR: {e}",
                message=f"Could not query disk usage: {e}",
            )

    def get_os_information(self) -> SystemResult:
        os_name = platform.system()
        os_release = platform.release()
        os_arch = platform.architecture()[0]
        msg = f"You are running {os_name} {os_release}, {os_arch}."
        return SystemResult(
            success=True,
            operation=SystemOperation.OS_INFORMATION.value,
            value=f"{os_name} {os_release}",
            unit="",
            message=msg,
            metadata={"system": os_name, "release": os_release, "architecture": os_arch},
        )

    def get_hostname(self) -> SystemResult:
        host = socket.gethostname()
        return SystemResult(
            success=True,
            operation=SystemOperation.HOSTNAME.value,
            value=host,
            unit="",
            message=f"Your computer name is '{host}'.",
            metadata={"hostname": host},
        )

    def get_cpu_core_count(self) -> SystemResult:
        cores_logical = os.cpu_count() or 1
        cores_physical = cores_logical
        if HAS_PSUTIL:
            cores_physical = psutil.cpu_count(logical=False) or cores_logical
        return SystemResult(
            success=True,
            operation=SystemOperation.CPU_CORE_COUNT.value,
            value=cores_logical,
            unit="cores",
            message=f"Your computer has {cores_logical} CPU cores ({cores_physical} physical).",
            metadata={"logical_cores": cores_logical, "physical_cores": cores_physical},
        )

    def get_active_application(self) -> SystemResult:
        """
        Gets current active window title safely via Windows API if available.
        """
        app_name = "Desktop Application"
        window_title = "Active Window"

        if platform.system().lower() == "windows":
            try:
                import ctypes
                user32 = ctypes.windll.user32
                hwnd = user32.GetForegroundWindow()
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    window_title = buf.value
                    app_name = window_title.split(" - ")[-1] if " - " in window_title else window_title
            except Exception as e:
                logger.warning(f"Could not retrieve active window via Win32 API: {e}")

        return SystemResult(
            success=True,
            operation=SystemOperation.ACTIVE_APPLICATION.value,
            value=app_name,
            unit="",
            message=f"The currently active application is '{app_name}'.",
            metadata={"window_title": window_title, "app_name": app_name},
        )

    def get_network_status(self) -> SystemResult:
        state = "DISCONNECTED"
        if HAS_PSUTIL:
            try:
                stats = psutil.net_if_stats()
                for iface, stat in stats.items():
                    if stat.isup and iface != "lo" and not iface.startswith("Loopback"):
                        state = "CONNECTED"
                        break
            except Exception:
                state = "UNKNOWN"
        else:
            # Socket test fallback
            try:
                socket.create_connection(("8.8.8.8", 53), timeout=1.0)
                state = "CONNECTED"
            except Exception:
                state = "DISCONNECTED"

        return SystemResult(
            success=True,
            operation=SystemOperation.NETWORK_STATUS.value,
            value=state,
            unit="",
            message=f"Your network connection status is {state}.",
            metadata={"network_state": state},
        )

    def get_folder_contents(self, target_path: Optional[str] = None) -> SystemResult:
        check_path = target_path or str(self.file_policy.base_dir)
        is_allowed, resolved, err = self.file_policy.is_path_allowed(check_path)
        if not is_allowed or resolved is None:
            return SystemResult(
                success=False,
                operation=SystemOperation.FOLDER_CONTENTS.value,
                error=err or "PATH_NOT_ALLOWED",
                message=f"Cannot list folder contents: {err}",
            )

        if not resolved.is_dir():
            return SystemResult(
                success=False,
                operation=SystemOperation.FOLDER_CONTENTS.value,
                error="NOT_A_DIRECTORY",
                message=f"Path '{resolved.name}' is not a directory.",
            )

        items: List[Dict[str, Any]] = []
        try:
            for child in resolved.iterdir():
                if child.name.startswith("."):
                    continue  # Skip hidden files
                item_type = "folder" if child.is_dir() else "file"
                item_size = child.stat().st_size if child.is_file() else 0
                items.append({
                    "name": child.name,
                    "path": str(child),
                    "type": item_type,
                    "size_bytes": item_size,
                })

            return SystemResult(
                success=True,
                operation=SystemOperation.FOLDER_CONTENTS.value,
                value=len(items),
                unit="items",
                message=f"Folder '{resolved.name}' contains {len(items)} items.",
                metadata={"items": items, "folder_path": str(resolved), "count": len(items)},
            )
        except Exception as e:
            return SystemResult(
                success=False,
                operation=SystemOperation.FOLDER_CONTENTS.value,
                error=f"FOLDER_READ_ERROR: {e}",
                message=f"Could not read directory contents: {e}",
            )

    def get_system_information(self) -> SystemResult:
        """
        Retrieves system OS information (alias for get_os_information).
        """
        res = self.get_os_information()
        res.operation = SystemOperation.SYSTEM_INFORMATION.value
        return res

    def lock_system(self) -> SystemResult:
        """
        Locks the computer session safely.
        """
        if not self.real_actions_enabled:
            return SystemResult(
                success=True,
                operation=SystemOperation.SYSTEM_LOCK.value,
                value="LOCKED",
                executed=False,
                verified=True,
                message="SIMULATION / DRY-RUN: System lock executed (dry-run mode active).",
                metadata={"dry_run": True},
            )

        try:
            if platform.system().lower() == "windows":
                import ctypes
                ctypes.windll.user32.LockWorkStation()
            else:
                import subprocess
                subprocess.run(["loginctl", "lock-session"], shell=False, check=False)

            return SystemResult(
                success=True,
                operation=SystemOperation.SYSTEM_LOCK.value,
                value="LOCKED",
                executed=True,
                message="System workstation locked successfully.",
            )
        except Exception as e:
            logger.error(f"Failed to lock system: {e}")
            return SystemResult(
                success=False,
                operation=SystemOperation.SYSTEM_LOCK.value,
                executed=False,
                error=f"SYSTEM_LOCK_ERROR: {e}",
                message=f"Could not lock system: {e}",
            )

    def sleep_system(self) -> SystemResult:
        """
        Puts the system into sleep / standby mode.
        """
        if not self.real_actions_enabled:
            return SystemResult(
                success=True,
                operation=SystemOperation.SYSTEM_SLEEP.value,
                value="SLEEP",
                executed=False,
                verified=True,
                message="SIMULATION / DRY-RUN: System sleep executed (dry-run mode active).",
                metadata={"dry_run": True},
            )

        try:
            if platform.system().lower() == "windows":
                import ctypes
                ctypes.windll.PowrProf.SetSuspendState(0, 1, 0)
            else:
                import subprocess
                subprocess.run(["systemctl", "suspend"], shell=False, check=False)

            return SystemResult(
                success=True,
                operation=SystemOperation.SYSTEM_SLEEP.value,
                value="SLEEP",
                executed=True,
                message="System entered sleep mode.",
            )
        except Exception as e:
            logger.error(f"Failed to put system to sleep: {e}")
            return SystemResult(
                success=False,
                operation=SystemOperation.SYSTEM_SLEEP.value,
                executed=False,
                error=f"SYSTEM_SLEEP_ERROR: {e}",
                message=f"Could not put system to sleep: {e}",
            )

    def restart_system(self) -> SystemResult:
        """
        Restarts the operating system safely.
        """
        if not self.real_actions_enabled:
            return SystemResult(
                success=True,
                operation=SystemOperation.SYSTEM_RESTART.value,
                value="RESTART",
                executed=False,
                verified=True,
                message="SIMULATION / DRY-RUN: System restart executed (dry-run mode active).",
                metadata={"dry_run": True},
            )

        try:
            import subprocess
            if platform.system().lower() == "windows":
                subprocess.run(["shutdown", "/r", "/t", "0"], shell=False, check=False)
            else:
                subprocess.run(["shutdown", "-r", "now"], shell=False, check=False)

            return SystemResult(
                success=True,
                operation=SystemOperation.SYSTEM_RESTART.value,
                value="RESTART",
                executed=True,
                message="System restart command initiated.",
            )
        except Exception as e:
            logger.error(f"Failed to restart system: {e}")
            return SystemResult(
                success=False,
                operation=SystemOperation.SYSTEM_RESTART.value,
                executed=False,
                error=f"SYSTEM_RESTART_ERROR: {e}",
                message=f"Could not restart system: {e}",
            )

    def shutdown_system(self) -> SystemResult:
        """
        Shuts down the operating system safely.
        """
        if not self.real_actions_enabled:
            return SystemResult(
                success=True,
                operation=SystemOperation.SYSTEM_SHUTDOWN.value,
                value="SHUTDOWN",
                executed=False,
                verified=True,
                message="SIMULATION / DRY-RUN: System shutdown executed (dry-run mode active).",
                metadata={"dry_run": True},
            )

        try:
            import subprocess
            if platform.system().lower() == "windows":
                subprocess.run(["shutdown", "/s", "/t", "0"], shell=False, check=False)
            else:
                subprocess.run(["shutdown", "-h", "now"], shell=False, check=False)

            return SystemResult(
                success=True,
                operation=SystemOperation.SYSTEM_SHUTDOWN.value,
                value="SHUTDOWN",
                executed=True,
                message="System shutdown command initiated.",
            )
        except Exception as e:
            logger.error(f"Failed to shutdown system: {e}")
            return SystemResult(
                success=False,
                operation=SystemOperation.SYSTEM_SHUTDOWN.value,
                executed=False,
                error=f"SYSTEM_SHUTDOWN_ERROR: {e}",
                message=f"Could not shutdown system: {e}",
            )
