"""
Action executor implementation for Part 8, Part 21 & Part 22 — Safe Computer Action Execution, Browser & File Automation.
Receives validated ValidationResult and performs explicit OS actions via PyAutoGUI, ApplicationController, BrowserController, and FileController.
"""

from typing import Any, Dict, Optional, Set, Tuple
import pyautogui
from action.action_result import ActionResult
from application.application_controller import ApplicationController
from browser.browser_controller import BrowserController
from file.file_controller import FileController
from system.system_controller import SystemController
from safety.validation_result import ValidationResult
from utils.config_loader import load_config
from utils.logger import logger

EXECUTABLE_INTENTS: Set[str] = {
    "MOVE_CURSOR",
    "LEFT_CLICK",
    "RIGHT_CLICK",
    "DOUBLE_CLICK",
    "SCROLL_UP",
    "SCROLL_DOWN",
    "COPY",
    "PASTE",
    "STOP_CONTROL",
    "OPEN_APPLICATION",
    "CLOSE_APPLICATION",
    "SEARCH",
    "GO_BACK",
    "GO_FORWARD",
    "REFRESH",
    "OPEN_URL",
    "NEW_TAB",
    "CLOSE_TAB",
    "CLOSE_BROWSER",
    "DOWNLOAD",
    "UPLOAD",
    "OPEN_FILE",
    "FIND_FILE",
    "CREATE_FILE",
    "CREATE_FOLDER",
    "RENAME_FILE",
    "MOVE_FILE",
    "COPY_FILE",
    "DELETE_FILE",
    "DELETE_FOLDER",
    # Part 23 System Info
    "CPU_USAGE",
    "GET_CPU_USAGE",
    "MEMORY_USAGE",
    "GET_MEMORY_USAGE",
    "MEMORY_TOTAL",
    "GET_MEMORY_TOTAL",
    "MEMORY_AVAILABLE",
    "GET_MEMORY_AVAILABLE",
    "BATTERY_STATUS",
    "GET_BATTERY_STATUS",
    "DISK_USAGE",
    "GET_DISK_USAGE",
    "OS_INFORMATION",
    "GET_OS_INFORMATION",
    "HOSTNAME",
    "GET_HOSTNAME",
    "CPU_CORE_COUNT",
    "GET_CPU_CORE_COUNT",
    "ACTIVE_APPLICATION",
    "GET_ACTIVE_APPLICATION",
    "NETWORK_STATUS",
    "GET_NETWORK_STATUS",
    "FOLDER_CONTENTS",
    "GET_FOLDER_CONTENTS",
    "SYSTEM_INFORMATION",
    "GET_SYSTEM_INFORMATION",
    "SYSTEM_LOCK",
    "LOCK_SYSTEM",
    "SYSTEM_SLEEP",
    "SLEEP_SYSTEM",
    "SYSTEM_RESTART",
    "RESTART_SYSTEM",
    "SYSTEM_SHUTDOWN",
    "SHUTDOWN_SYSTEM",
}


class ActionExecutor:
    """
    Executes validated computer control commands through PyAutoGUI, ApplicationController, BrowserController, FileController, and SystemController with strict safety gates.
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        application_controller: Optional[ApplicationController] = None,
        browser_controller: Optional[BrowserController] = None,
        file_controller: Optional[FileController] = None,
        system_controller: Optional[SystemController] = None,
        audit_logger: Optional[Any] = None,
    ) -> None:
        """
        Initialize ActionExecutor with controllers and PyAutoGUI safety settings.
        """
        self.audit_logger = audit_logger
        if config is None:
            full_config = load_config()
            config = full_config.get("action", {})

        self.enabled: bool = bool(config.get("enabled", True))
        self.scroll_amount: int = int(config.get("scroll_amount", 1))
        self.pyautogui_pause: float = float(config.get("pyautogui_pause", 0.05))

        self.application_controller: ApplicationController = (
            application_controller or ApplicationController()
        )
        self.browser_controller: BrowserController = (
            browser_controller or BrowserController()
        )
        self.file_controller: FileController = (
            file_controller or FileController()
        )
        self.system_controller: SystemController = (
            system_controller or SystemController()
        )

        # Enforce PyAutoGUI safety configurations
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = self.pyautogui_pause

        logger.info(
            f"ActionExecutor initialized | enabled={self.enabled}, "
            f"scroll_amount={self.scroll_amount}, pause={self.pyautogui_pause}s"
        )

    def execute(
        self,
        validation_result: Any,
        coordinates: Optional[Tuple[int, int]] = None,
        parameters: Optional[Dict[str, Any]] = None,
        target: Optional[str] = None,
    ) -> ActionResult:
        """
        Execute a validated intent after verifying safety gate conditions.

        Args:
            validation_result (ValidationResult): Validated intent result.
            coordinates (Optional[Tuple[int, int]]): Required coordinates for MOVE_CURSOR.
            parameters (Optional[Dict[str, Any]]): Extracted intent parameters.
            target (Optional[str]): Explicit intent target.

        Returns:
            ActionResult: Structured result indicating whether action was executed or blocked.
        """
        intent_raw = getattr(validation_result, "intent", "UNKNOWN") if validation_result else "UNKNOWN"
        intent = str(intent_raw).upper() if intent_raw else "UNKNOWN"

        if intent not in ("NONE", "UNKNOWN"):
            logger.info(f"[VOICE 10] ActionExecutor received = {intent}")
            logger.info(f"[VOICE 11] ActionExecutor enabled = {self.enabled}")

        # 1. Module enablement check
        if not self.enabled:
            if intent not in ("NONE", "UNKNOWN"):
                logger.warning(f"ACTION BLOCKED: reason = ActionExecutor disabled (enabled={self.enabled})")
            return ActionResult(
                success=False,
                action=intent,
                message="Action module is disabled in configuration.",
                executed=False,
            )

        # 2. Strict Validation Gate
        if validation_result is None:
            logger.warning("ACTION BLOCKED: reason = ValidationResult is None")
            return ActionResult(
                success=False,
                action="UNKNOWN",
                message="ValidationResult is None.",
                executed=False,
            )

        is_valid = getattr(validation_result, "is_valid", False)
        is_safe = getattr(validation_result, "is_safe", False)
        reason = getattr(validation_result, "reason", "Validation check failed")

        if not is_valid or not is_safe:
            if intent not in ("NONE", "UNKNOWN"):
                logger.warning(f"ACTION BLOCKED: reason = Validation gate failed (is_valid={is_valid}, is_safe={is_safe}, detail='{reason}')")
            return ActionResult(
                success=False,
                action=intent,
                message=f"Action blocked by validation gate: {reason}",
                executed=False,
            )

        # 3. Explicit Intent Allow-List Check
        if intent not in EXECUTABLE_INTENTS:
            logger.warning(f"ACTION BLOCKED: reason = Intent '{intent}' not in EXECUTABLE_INTENTS")
            return ActionResult(
                success=False,
                action=intent,
                message=f"Action '{intent}' is not supported by ActionExecutor.",
                executed=False,
            )

        # 4. Safe Execution of Explicit Commands
        try:
            if intent == "LEFT_CLICK":
                logger.info("[VOICE 12] Executing pyautogui.click(button='left')")
                pyautogui.click(button="left")
                act_res = ActionResult(
                    success=True,
                    action="LEFT_CLICK",
                    message="Performed single left click.",
                    executed=True,
                )
                logger.info(f"[VOICE 13] ActionResult = success={act_res.success} executed={act_res.executed}")
                return act_res

            if intent == "RIGHT_CLICK":
                logger.info("[VOICE 12] Executing pyautogui.click(button='right')")
                pyautogui.click(button="right")
                act_res = ActionResult(
                    success=True,
                    action="RIGHT_CLICK",
                    message="Performed single right click.",
                    executed=True,
                )
                logger.info(f"[VOICE 13] ActionResult = success={act_res.success} executed={act_res.executed}")
                return act_res

            if intent == "DOUBLE_CLICK":
                logger.info("[VOICE 12] Executing pyautogui.doubleClick()")
                pyautogui.doubleClick()
                act_res = ActionResult(
                    success=True,
                    action="DOUBLE_CLICK",
                    message="Performed double click.",
                    executed=True,
                )
                logger.info(f"[VOICE 13] ActionResult = success={act_res.success} executed={act_res.executed}")
                return act_res

            if intent == "SCROLL_UP":
                logger.info(f"[VOICE 12] Executing pyautogui.scroll(+{self.scroll_amount})")
                pyautogui.scroll(+self.scroll_amount)
                act_res = ActionResult(
                    success=True,
                    action="SCROLL_UP",
                    message=f"Scrolled up by {self.scroll_amount}.",
                    executed=True,
                )
                logger.info(f"[VOICE 13] ActionResult = success={act_res.success} executed={act_res.executed}")
                return act_res

            if intent == "SCROLL_DOWN":
                logger.info(f"[VOICE 12] Executing pyautogui.scroll(-{self.scroll_amount})")
                pyautogui.scroll(-self.scroll_amount)
                act_res = ActionResult(
                    success=True,
                    action="SCROLL_DOWN",
                    message=f"Scrolled down by {self.scroll_amount}.",
                    executed=True,
                )
                logger.info(f"[VOICE 13] ActionResult = success={act_res.success} executed={act_res.executed}")
                return act_res

            if intent == "COPY":
                logger.info("[VOICE 12] Executing pyautogui.hotkey('ctrl', 'c')")
                pyautogui.hotkey("ctrl", "c")
                act_res = ActionResult(
                    success=True,
                    action="COPY",
                    message="Executed hotkey Ctrl+C.",
                    executed=True,
                )
                logger.info(f"[VOICE 13] ActionResult = success={act_res.success} executed={act_res.executed}")
                return act_res

            if intent == "PASTE":
                logger.info("[VOICE 12] Executing pyautogui.hotkey('ctrl', 'v')")
                pyautogui.hotkey("ctrl", "v")
                act_res = ActionResult(
                    success=True,
                    action="PASTE",
                    message="Executed hotkey Ctrl+V.",
                    executed=True,
                )
                logger.info(f"[VOICE 13] ActionResult = success={act_res.success} executed={act_res.executed}")
                return act_res

            if intent == "STOP_CONTROL":
                pyautogui.mouseUp(button="left")
                pyautogui.mouseUp(button="right")
                return ActionResult(
                    success=True,
                    action="STOP_CONTROL",
                    message="Emergency stop executed: mouse buttons released.",
                    executed=True,
                )

            if intent == "MOVE_CURSOR":
                if coordinates is None or not isinstance(coordinates, (tuple, list)) or len(coordinates) != 2:
                    return ActionResult(
                        success=False,
                        action="MOVE_CURSOR",
                        message="MOVE_CURSOR requires valid coordinates tuple (x, y).",
                        executed=False,
                    )

                x, y = coordinates[0], coordinates[1]
                if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                    return ActionResult(
                        success=False,
                        action="MOVE_CURSOR",
                        message="MOVE_CURSOR coordinates must be numeric.",
                        executed=False,
                    )

                screen_w, screen_h = pyautogui.size()
                if x < 0 or y < 0 or x > screen_w or y > screen_h:
                    return ActionResult(
                        success=False,
                        action="MOVE_CURSOR",
                        message=f"Coordinates ({x}, {y}) are outside screen bounds (0-{screen_w}, 0-{screen_h}).",
                        executed=False,
                    )

                pyautogui.moveTo(int(x), int(y))
                return ActionResult(
                    success=True,
                    action="MOVE_CURSOR",
                    message=f"Moved cursor to ({int(x)}, {int(y)}).",
                    executed=True,
                )

            if intent == "OPEN_APPLICATION":
                app_target = (
                    target
                    or (parameters.get("application") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                    or (parameters.get("app_name") if parameters else None)
                    or getattr(validation_result, "target", None)
                    or (
                        getattr(validation_result, "parameters", {}).get("application")
                        if hasattr(validation_result, "parameters")
                        and isinstance(getattr(validation_result, "parameters"), dict)
                        else None
                    )
                )
                if not app_target or not str(app_target).strip():
                    logger.warning("ACTION BLOCKED: MISSING_PARAMETER for OPEN_APPLICATION")
                    return ActionResult(
                        success=False,
                        action="OPEN_APPLICATION",
                        message="MISSING_PARAMETER: Application target parameter is required.",
                        executed=False,
                    )

                if self.browser_controller.registry.is_allowed(str(app_target)):
                    b_res = self.browser_controller.open_browser(app_target)
                    return ActionResult(
                        success=b_res.success,
                        action="OPEN_APPLICATION",
                        message=b_res.message,
                        executed=b_res.executed,
                        metadata=b_res.to_dict(),
                    )

                app_res = self.application_controller.open_application(app_target)
                return ActionResult(
                    success=app_res.success,
                    action="OPEN_APPLICATION",
                    message=app_res.message,
                    executed=app_res.executed,
                    metadata=app_res.to_dict(),
                )

            if intent == "CLOSE_APPLICATION":
                app_target = (
                    target
                    or (parameters.get("application") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                    or (parameters.get("app_name") if parameters else None)
                    or getattr(validation_result, "target", None)
                    or (
                        getattr(validation_result, "parameters", {}).get("application")
                        if hasattr(validation_result, "parameters")
                        and isinstance(getattr(validation_result, "parameters"), dict)
                        else None
                    )
                )
                if not app_target or not str(app_target).strip():
                    logger.warning("ACTION BLOCKED: MISSING_PARAMETER for CLOSE_APPLICATION")
                    return ActionResult(
                        success=False,
                        action="CLOSE_APPLICATION",
                        message="MISSING_PARAMETER: Application target parameter is required.",
                        executed=False,
                    )

                if self.browser_controller.active_browser_name and self.browser_controller.registry.resolve(str(app_target)):
                    b_res = self.browser_controller.close_browser()
                    return ActionResult(
                        success=b_res.success,
                        action="CLOSE_APPLICATION",
                        message=b_res.message,
                        executed=b_res.executed,
                        metadata=b_res.to_dict(),
                    )

                app_res = self.application_controller.close_application(app_target)
                return ActionResult(
                    success=app_res.success,
                    action="CLOSE_APPLICATION",
                    message=app_res.message,
                    executed=app_res.executed,
                    metadata=app_res.to_dict(),
                )

            # BROWSER INTENTS
            if intent == "SEARCH":
                query_val = (
                    target
                    or (parameters.get("query") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                    or getattr(validation_result, "target", None)
                    or (
                        getattr(validation_result, "parameters", {}).get("query")
                        if hasattr(validation_result, "parameters")
                        and isinstance(getattr(validation_result, "parameters"), dict)
                        else None
                    )
                )
                if not query_val or not str(query_val).strip():
                    logger.warning("ACTION BLOCKED: MISSING_PARAMETER for SEARCH")
                    return ActionResult(
                        success=False,
                        action="SEARCH",
                        message="MISSING_PARAMETER: Search query parameter is required.",
                        executed=False,
                    )

                b_res = self.browser_controller.search(str(query_val))
                return ActionResult(
                    success=b_res.success,
                    action="SEARCH",
                    message=b_res.message,
                    executed=b_res.executed,
                    metadata=b_res.to_dict(),
                )

            if intent == "OPEN_URL":
                url_val = (
                    target
                    or (parameters.get("url") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                    or getattr(validation_result, "target", None)
                    or (
                        getattr(validation_result, "parameters", {}).get("url")
                        if hasattr(validation_result, "parameters")
                        and isinstance(getattr(validation_result, "parameters"), dict)
                        else None
                    )
                )
                if not url_val or not str(url_val).strip():
                    logger.warning("ACTION BLOCKED: MISSING_PARAMETER for OPEN_URL")
                    return ActionResult(
                        success=False,
                        action="OPEN_URL",
                        message="MISSING_PARAMETER: URL parameter is required for OPEN_URL.",
                        executed=False,
                    )

                b_res = self.browser_controller.navigate(str(url_val))
                return ActionResult(
                    success=b_res.success,
                    action="OPEN_URL",
                    message=b_res.message,
                    executed=b_res.executed,
                    metadata=b_res.to_dict(),
                )

            if intent == "GO_BACK":
                b_res = self.browser_controller.back()
                return ActionResult(
                    success=b_res.success,
                    action="GO_BACK",
                    message=b_res.message,
                    executed=b_res.executed,
                    metadata=b_res.to_dict(),
                )

            if intent == "GO_FORWARD":
                b_res = self.browser_controller.forward()
                return ActionResult(
                    success=b_res.success,
                    action="GO_FORWARD",
                    message=b_res.message,
                    executed=b_res.executed,
                    metadata=b_res.to_dict(),
                )

            if intent == "REFRESH":
                b_res = self.browser_controller.refresh()
                return ActionResult(
                    success=b_res.success,
                    action="REFRESH",
                    message=b_res.message,
                    executed=b_res.executed,
                    metadata=b_res.to_dict(),
                )

            if intent == "NEW_TAB":
                url_val = (
                    target
                    or (parameters.get("url") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                b_res = self.browser_controller.new_tab(url=url_val)
                return ActionResult(
                    success=b_res.success,
                    action="NEW_TAB",
                    message=b_res.message,
                    executed=b_res.executed,
                    metadata=b_res.to_dict(),
                )

            if intent == "CLOSE_TAB":
                b_res = self.browser_controller.close_tab()
                return ActionResult(
                    success=b_res.success,
                    action="CLOSE_TAB",
                    message=b_res.message,
                    executed=b_res.executed,
                    metadata=b_res.to_dict(),
                )

            if intent == "CLOSE_BROWSER":
                b_res = self.browser_controller.close_browser()
                return ActionResult(
                    success=b_res.success,
                    action="CLOSE_BROWSER",
                    message=b_res.message,
                    executed=b_res.executed,
                    metadata=b_res.to_dict(),
                )

            # FILE & DOWNLOAD AUTOMATION INTENTS (Part 22)
            if intent == "CREATE_FOLDER":
                folder_name = (
                    target
                    or (parameters.get("folder_name") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                    or (parameters.get("name") if parameters else None)
                )
                if not folder_name or not str(folder_name).strip():
                    return ActionResult(
                        success=False,
                        action="CREATE_FOLDER",
                        message="MISSING_PARAMETER: folder_name is required for CREATE_FOLDER.",
                        executed=False,
                    )

                f_res = self.file_controller.create_folder(str(folder_name))
                return ActionResult(
                    success=f_res.success,
                    action="CREATE_FOLDER",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "CREATE_FILE":
                file_name = (
                    target
                    or (parameters.get("filename") if parameters else None)
                    or (parameters.get("file_name") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                if not file_name or not str(file_name).strip():
                    return ActionResult(
                        success=False,
                        action="CREATE_FILE",
                        message="MISSING_PARAMETER: filename is required for CREATE_FILE.",
                        executed=False,
                    )

                content = parameters.get("content") if parameters else None
                f_res = self.file_controller.create_file(str(file_name), content=content)
                return ActionResult(
                    success=f_res.success,
                    action="CREATE_FILE",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "DELETE_FILE":
                target_path = (
                    target
                    or (parameters.get("path") if parameters else None)
                    or (parameters.get("file_path") if parameters else None)
                    or (parameters.get("filename") if parameters else None)
                    or (parameters.get("file_name") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                if not target_path or not str(target_path).strip():
                    return ActionResult(
                        success=False,
                        action="DELETE_FILE",
                        message="MISSING_PARAMETER: target path is required for DELETE_FILE.",
                        executed=False,
                    )

                f_res = self.file_controller.delete_file(str(target_path))
                return ActionResult(
                    success=f_res.success,
                    action="DELETE_FILE",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "DELETE_FOLDER":
                target_path = (
                    target
                    or (parameters.get("path") if parameters else None)
                    or (parameters.get("folder_path") if parameters else None)
                    or (parameters.get("folder_name") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                if not target_path or not str(target_path).strip():
                    return ActionResult(
                        success=False,
                        action="DELETE_FOLDER",
                        message="MISSING_PARAMETER: target path is required for DELETE_FOLDER.",
                        executed=False,
                    )

                f_res = self.file_controller.delete_folder(str(target_path))
                return ActionResult(
                    success=f_res.success,
                    action="DELETE_FOLDER",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "FIND_FILE":
                query_val = (
                    target
                    or (parameters.get("query") if parameters else None)
                    or (parameters.get("filename") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                if not query_val or not str(query_val).strip():
                    return ActionResult(
                        success=False,
                        action="FIND_FILE",
                        message="MISSING_PARAMETER: search query is required for FIND_FILE.",
                        executed=False,
                    )

                f_res = self.file_controller.find_file(str(query_val))
                return ActionResult(
                    success=f_res.success,
                    action="FIND_FILE",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "OPEN_FILE":
                file_val = (
                    target
                    or (parameters.get("file_path") if parameters else None)
                    or (parameters.get("file") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                if not file_val or not str(file_val).strip():
                    return ActionResult(
                        success=False,
                        action="OPEN_FILE",
                        message="MISSING_PARAMETER: file path target is required for OPEN_FILE.",
                        executed=False,
                    )

                f_res = self.file_controller.open_file(str(file_val))
                return ActionResult(
                    success=f_res.success,
                    action="OPEN_FILE",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "RENAME_FILE":
                src_val = (
                    target
                    or (parameters.get("old_name") if parameters else None)
                    or (parameters.get("source") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                new_name = (parameters.get("new_name") if parameters else None) or (parameters.get("destination") if parameters else None)
                if not src_val or not str(src_val).strip():
                    return ActionResult(
                        success=False,
                        action="RENAME_FILE",
                        message="MISSING_PARAMETER: Source file parameter is required for RENAME_FILE.",
                        executed=False,
                    )
                if not new_name or not str(new_name).strip():
                    return ActionResult(
                        success=False,
                        action="RENAME_FILE",
                        message="MISSING_PARAMETER: new_name parameter is required for RENAME_FILE.",
                        executed=False,
                    )

                f_res = self.file_controller.rename_file(str(src_val), str(new_name))
                return ActionResult(
                    success=f_res.success,
                    action="RENAME_FILE",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "MOVE_FILE":
                src_val = (
                    target
                    or (parameters.get("source") if parameters else None)
                    or (parameters.get("file") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                dest_val = (
                    (parameters.get("destination") if parameters else None)
                    or (parameters.get("dest") if parameters else None)
                    or (parameters.get("destination_folder") if parameters else None)
                )
                if not src_val or not str(src_val).strip():
                    return ActionResult(
                        success=False,
                        action="MOVE_FILE",
                        message="MISSING_PARAMETER: Source file parameter is required for MOVE_FILE.",
                        executed=False,
                    )
                if not dest_val or not str(dest_val).strip():
                    return ActionResult(
                        success=False,
                        action="MOVE_FILE",
                        message="MISSING_PARAMETER: Destination directory parameter is required for MOVE_FILE.",
                        executed=False,
                    )

                f_res = self.file_controller.move_file(str(src_val), str(dest_val))
                return ActionResult(
                    success=f_res.success,
                    action="MOVE_FILE",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "COPY_FILE":
                src_val = (
                    target
                    or (parameters.get("source") if parameters else None)
                    or (parameters.get("file") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                dest_val = (
                    (parameters.get("destination") if parameters else None)
                    or (parameters.get("dest") if parameters else None)
                    or (parameters.get("destination_folder") if parameters else None)
                )
                if not src_val or not str(src_val).strip():
                    return ActionResult(
                        success=False,
                        action="COPY_FILE",
                        message="MISSING_PARAMETER: Source file parameter is required for COPY_FILE.",
                        executed=False,
                    )
                if not dest_val or not str(dest_val).strip():
                    return ActionResult(
                        success=False,
                        action="COPY_FILE",
                        message="MISSING_PARAMETER: Destination directory parameter is required for COPY_FILE.",
                        executed=False,
                    )

                f_res = self.file_controller.copy_file(str(src_val), str(dest_val))
                return ActionResult(
                    success=f_res.success,
                    action="COPY_FILE",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "DOWNLOAD":
                url_val = (
                    target
                    or (parameters.get("url") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                    or (parameters.get("filename") if parameters else None)
                )
                if not url_val or not str(url_val).strip():
                    return ActionResult(
                        success=False,
                        action="DOWNLOAD",
                        message="MISSING_PARAMETER: Download URL is required for DOWNLOAD.",
                        executed=False,
                    )

                dest_dir = (parameters.get("destination") if parameters else None) or (parameters.get("dest") if parameters else None)
                filename_param = (parameters.get("filename") if parameters else None)
                f_res = self.file_controller.download_file(str(url_val), destination_dir=dest_dir, filename=filename_param)
                return ActionResult(
                    success=f_res.success,
                    action="DOWNLOAD",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            if intent == "UPLOAD":
                src_val = (
                    target
                    or (parameters.get("source") if parameters else None)
                    or (parameters.get("file") if parameters else None)
                    or (parameters.get("target") if parameters else None)
                )
                if not src_val or not str(src_val).strip():
                    return ActionResult(
                        success=False,
                        action="UPLOAD",
                        message="MISSING_PARAMETER: Source file parameter is required for UPLOAD.",
                        executed=False,
                    )

                dest_target = (parameters.get("destination") if parameters else None)
                f_res = self.file_controller.upload_file(str(src_val), destination_target=dest_target)
                return ActionResult(
                    success=f_res.success,
                    action="UPLOAD",
                    message=f_res.message,
                    executed=f_res.executed,
                    metadata=f_res.to_dict(),
                )

            # System Information Read-Only Intents (Part 23)
            system_intents_map = {
                "CPU_USAGE": "CPU_USAGE",
                "GET_CPU_USAGE": "CPU_USAGE",
                "MEMORY_USAGE": "MEMORY_USAGE",
                "GET_MEMORY_USAGE": "MEMORY_USAGE",
                "MEMORY_TOTAL": "MEMORY_TOTAL",
                "GET_MEMORY_TOTAL": "MEMORY_TOTAL",
                "MEMORY_AVAILABLE": "MEMORY_AVAILABLE",
                "GET_MEMORY_AVAILABLE": "MEMORY_AVAILABLE",
                "BATTERY_STATUS": "BATTERY_STATUS",
                "GET_BATTERY_STATUS": "BATTERY_STATUS",
                "DISK_USAGE": "DISK_USAGE",
                "GET_DISK_USAGE": "DISK_USAGE",
                "OS_INFORMATION": "OS_INFORMATION",
                "GET_OS_INFORMATION": "OS_INFORMATION",
                "HOSTNAME": "HOSTNAME",
                "GET_HOSTNAME": "HOSTNAME",
                "CPU_CORE_COUNT": "CPU_CORE_COUNT",
                "GET_CPU_CORE_COUNT": "CPU_CORE_COUNT",
                "ACTIVE_APPLICATION": "ACTIVE_APPLICATION",
                "GET_ACTIVE_APPLICATION": "ACTIVE_APPLICATION",
                "NETWORK_STATUS": "NETWORK_STATUS",
                "GET_NETWORK_STATUS": "NETWORK_STATUS",
                "FOLDER_CONTENTS": "FOLDER_CONTENTS",
                "GET_FOLDER_CONTENTS": "FOLDER_CONTENTS",
                "SYSTEM_INFORMATION": "SYSTEM_INFORMATION",
                "GET_SYSTEM_INFORMATION": "SYSTEM_INFORMATION",
                "SYSTEM_LOCK": "SYSTEM_LOCK",
                "LOCK_SYSTEM": "SYSTEM_LOCK",
                "SYSTEM_SLEEP": "SYSTEM_SLEEP",
                "SLEEP_SYSTEM": "SYSTEM_SLEEP",
                "SYSTEM_RESTART": "SYSTEM_RESTART",
                "RESTART_SYSTEM": "SYSTEM_RESTART",
                "SYSTEM_SHUTDOWN": "SYSTEM_SHUTDOWN",
                "SHUTDOWN_SYSTEM": "SYSTEM_SHUTDOWN",
            }

            if intent in system_intents_map:
                sys_op = system_intents_map[intent]
                target_param = target or (parameters.get("path") if parameters else None) or (parameters.get("target") if parameters else None)
                s_res = self.system_controller.execute({
                    "operation": sys_op,
                    "target": target_param,
                    "parameters": parameters or {},
                })
                meta = s_res.to_dict()
                if s_res.metadata and isinstance(s_res.metadata, dict):
                    meta.update(s_res.metadata)
                return ActionResult(
                    success=s_res.success,
                    action=intent,
                    message=s_res.message,
                    executed=s_res.executed,
                    metadata=meta,
                )

        except pyautogui.FailSafeException:
            logger.warning("PyAutoGUI FailSafe triggered during action execution.")
            return ActionResult(
                success=False,
                action=intent,
                message="PyAutoGUI fail-safe triggered by mouse movement.",
                executed=False,
            )
        except pyautogui.PyAutoGUIException as e:
            logger.error(f"PyAutoGUI error executing '{intent}': {e}")
            return ActionResult(
                success=False,
                action=intent,
                message=f"PyAutoGUI exception occurred: {e}",
                executed=False,
            )
        except Exception as e:
            logger.error(f"Unexpected error executing '{intent}': {e}")
            return ActionResult(
                success=False,
                action=intent,
                message=f"Unexpected error executing action: {e}",
                executed=False,
            )

        return ActionResult(
            success=False,
            action=intent,
            message=f"Unhandled action '{intent}'.",
            executed=False,
        )
