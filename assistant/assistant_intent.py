"""
AssistantIntent and RiskLevel Enum Definitions for Part 11 — JARVIS Assistant Core Foundation.
Defines semantic vocabulary and safety risk classification for natural-language assistant requests.
PURE DECISION & CLASSIFICATION MODEL ONLY — NO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from enum import Enum, auto
from typing import Dict


class AssistantIntent(Enum):
    """
    Structured Assistant Intent Semantic Vocabulary.
    Represents internal canonical intent across all natural language inputs (English, Telugu, Hindi, etc.).
    """
    NONE = "NONE"
    CONVERSATION = "CONVERSATION"
    SEARCH = "SEARCH"

    # Application Control
    OPEN_APPLICATION = "OPEN_APPLICATION"
    CLOSE_APPLICATION = "CLOSE_APPLICATION"
    SWITCH_APPLICATION = "SWITCH_APPLICATION"

    # File & Web Automation Tasks
    DOWNLOAD = "DOWNLOAD"
    UPLOAD = "UPLOAD"
    OPEN_FILE = "OPEN_FILE"
    FIND_FILE = "FIND_FILE"
    CREATE_FILE = "CREATE_FILE"
    CREATE_FOLDER = "CREATE_FOLDER"
    RENAME_FILE = "RENAME_FILE"
    MOVE_FILE = "MOVE_FILE"
    COPY_FILE = "COPY_FILE"
    DELETE_FILE = "DELETE_FILE"

    # Screen & System Operations
    TAKE_SCREENSHOT = "TAKE_SCREENSHOT"
    TYPE_TEXT = "TYPE_TEXT"
    COPY_TEXT = "COPY_TEXT"
    PASTE_TEXT = "PASTE_TEXT"
    SELECT_TEXT = "SELECT_TEXT"
    SELECT_ALL = "SELECT_ALL"
    UNDO = "UNDO"
    REDO = "REDO"

    # Navigation & Interaction
    SCROLL_UP = "SCROLL_UP"
    SCROLL_DOWN = "SCROLL_DOWN"
    CLICK = "CLICK"
    RIGHT_CLICK = "RIGHT_CLICK"
    DOUBLE_CLICK = "DOUBLE_CLICK"
    GO_BACK = "GO_BACK"
    GO_FORWARD = "GO_FORWARD"
    REFRESH = "REFRESH"
    OPEN_URL = "OPEN_URL"
    NEW_TAB = "NEW_TAB"
    CLOSE_TAB = "CLOSE_TAB"
    CLOSE_BROWSER = "CLOSE_BROWSER"

    # Media Controls
    PLAY_MEDIA = "PLAY_MEDIA"
    PAUSE_MEDIA = "PAUSE_MEDIA"
    RESUME_MEDIA = "RESUME_MEDIA"
    NEXT_MEDIA = "NEXT_MEDIA"
    PREVIOUS_MEDIA = "PREVIOUS_MEDIA"
    VOLUME_UP = "VOLUME_UP"
    VOLUME_DOWN = "VOLUME_DOWN"
    MUTE = "MUTE"
    UNMUTE = "UNMUTE"

    # Read-Only System Information (Part 23)
    GET_CPU_USAGE = "GET_CPU_USAGE"
    GET_MEMORY_USAGE = "GET_MEMORY_USAGE"
    GET_MEMORY_TOTAL = "GET_MEMORY_TOTAL"
    GET_MEMORY_AVAILABLE = "GET_MEMORY_AVAILABLE"
    GET_BATTERY_STATUS = "GET_BATTERY_STATUS"
    GET_DISK_USAGE = "GET_DISK_USAGE"
    GET_OS_INFORMATION = "GET_OS_INFORMATION"
    GET_HOSTNAME = "GET_HOSTNAME"
    GET_CPU_CORE_COUNT = "GET_CPU_CORE_COUNT"
    GET_ACTIVE_APPLICATION = "GET_ACTIVE_APPLICATION"
    GET_NETWORK_STATUS = "GET_NETWORK_STATUS"
    GET_FOLDER_CONTENTS = "GET_FOLDER_CONTENTS"

    # System State Controls
    BRIGHTNESS_UP = "BRIGHTNESS_UP"
    BRIGHTNESS_DOWN = "BRIGHTNESS_DOWN"
    SYSTEM_LOCK = "SYSTEM_LOCK"
    SYSTEM_SLEEP = "SYSTEM_SLEEP"
    SYSTEM_SHUTDOWN = "SYSTEM_SHUTDOWN"
    SYSTEM_RESTART = "SYSTEM_RESTART"
    STOP_CONTROL = "STOP_CONTROL"

    # Task Scheduling & Automation (Part 28)
    SCHEDULE_TASK = "SCHEDULE_TASK"
    CANCEL_SCHEDULED_TASK = "CANCEL_SCHEDULED_TASK"
    LIST_SCHEDULED_TASKS = "LIST_SCHEDULED_TASKS"

    UNKNOWN = "UNKNOWN"

    def __str__(self) -> str:
        return self.value


class RiskLevel(Enum):
    """
    Safety Risk Classification Levels for Assistant Requests.
    Enforces preliminary risk assessment prior to safety management and action execution.
    """
    SAFE = "SAFE"
    LOW_RISK = "LOW_RISK"
    CONFIRMATION_REQUIRED = "CONFIRMATION_REQUIRED"
    HIGH_RISK = "HIGH_RISK"

    def __str__(self) -> str:
        return self.value


# Intent Default Risk Level Mapping
DEFAULT_RISK_MAPPING: Dict[AssistantIntent, RiskLevel] = {
    # SAFE
    AssistantIntent.NONE: RiskLevel.SAFE,
    AssistantIntent.CONVERSATION: RiskLevel.SAFE,
    AssistantIntent.SEARCH: RiskLevel.SAFE,
    AssistantIntent.SCROLL_UP: RiskLevel.SAFE,
    AssistantIntent.SCROLL_DOWN: RiskLevel.SAFE,
    AssistantIntent.CLICK: RiskLevel.SAFE,
    AssistantIntent.RIGHT_CLICK: RiskLevel.SAFE,
    AssistantIntent.DOUBLE_CLICK: RiskLevel.SAFE,
    AssistantIntent.COPY_TEXT: RiskLevel.SAFE,
    AssistantIntent.PASTE_TEXT: RiskLevel.SAFE,
    AssistantIntent.SELECT_TEXT: RiskLevel.SAFE,
    AssistantIntent.SELECT_ALL: RiskLevel.SAFE,
    AssistantIntent.UNDO: RiskLevel.SAFE,
    AssistantIntent.REDO: RiskLevel.SAFE,
    AssistantIntent.GO_BACK: RiskLevel.SAFE,
    AssistantIntent.GO_FORWARD: RiskLevel.SAFE,
    AssistantIntent.REFRESH: RiskLevel.SAFE,

    # Part 23 System Info Read-Only
    AssistantIntent.GET_CPU_USAGE: RiskLevel.SAFE,
    AssistantIntent.GET_MEMORY_USAGE: RiskLevel.SAFE,
    AssistantIntent.GET_MEMORY_TOTAL: RiskLevel.SAFE,
    AssistantIntent.GET_MEMORY_AVAILABLE: RiskLevel.SAFE,
    AssistantIntent.GET_BATTERY_STATUS: RiskLevel.SAFE,
    AssistantIntent.GET_DISK_USAGE: RiskLevel.SAFE,
    AssistantIntent.GET_OS_INFORMATION: RiskLevel.SAFE,
    AssistantIntent.GET_HOSTNAME: RiskLevel.SAFE,
    AssistantIntent.GET_CPU_CORE_COUNT: RiskLevel.SAFE,
    AssistantIntent.GET_ACTIVE_APPLICATION: RiskLevel.SAFE,
    AssistantIntent.GET_NETWORK_STATUS: RiskLevel.SAFE,
    AssistantIntent.GET_FOLDER_CONTENTS: RiskLevel.SAFE,
    AssistantIntent.LIST_SCHEDULED_TASKS: RiskLevel.SAFE,

    # LOW RISK
    AssistantIntent.OPEN_APPLICATION: RiskLevel.LOW_RISK,
    AssistantIntent.CLOSE_APPLICATION: RiskLevel.LOW_RISK,
    AssistantIntent.SWITCH_APPLICATION: RiskLevel.LOW_RISK,
    AssistantIntent.DOWNLOAD: RiskLevel.LOW_RISK,
    AssistantIntent.UPLOAD: RiskLevel.LOW_RISK,
    AssistantIntent.OPEN_FILE: RiskLevel.LOW_RISK,
    AssistantIntent.FIND_FILE: RiskLevel.LOW_RISK,
    AssistantIntent.CREATE_FILE: RiskLevel.LOW_RISK,
    AssistantIntent.CREATE_FOLDER: RiskLevel.LOW_RISK,
    AssistantIntent.RENAME_FILE: RiskLevel.LOW_RISK,
    AssistantIntent.MOVE_FILE: RiskLevel.LOW_RISK,
    AssistantIntent.COPY_FILE: RiskLevel.LOW_RISK,
    AssistantIntent.TAKE_SCREENSHOT: RiskLevel.LOW_RISK,
    AssistantIntent.TYPE_TEXT: RiskLevel.LOW_RISK,
    AssistantIntent.PLAY_MEDIA: RiskLevel.LOW_RISK,
    AssistantIntent.PAUSE_MEDIA: RiskLevel.LOW_RISK,
    AssistantIntent.RESUME_MEDIA: RiskLevel.LOW_RISK,
    AssistantIntent.NEXT_MEDIA: RiskLevel.LOW_RISK,
    AssistantIntent.PREVIOUS_MEDIA: RiskLevel.LOW_RISK,
    AssistantIntent.VOLUME_UP: RiskLevel.LOW_RISK,
    AssistantIntent.VOLUME_DOWN: RiskLevel.LOW_RISK,
    AssistantIntent.MUTE: RiskLevel.LOW_RISK,
    AssistantIntent.UNMUTE: RiskLevel.LOW_RISK,
    AssistantIntent.BRIGHTNESS_UP: RiskLevel.LOW_RISK,
    AssistantIntent.BRIGHTNESS_DOWN: RiskLevel.LOW_RISK,
    AssistantIntent.OPEN_URL: RiskLevel.LOW_RISK,
    AssistantIntent.NEW_TAB: RiskLevel.LOW_RISK,
    AssistantIntent.CLOSE_TAB: RiskLevel.LOW_RISK,
    AssistantIntent.SCHEDULE_TASK: RiskLevel.LOW_RISK,
    AssistantIntent.CANCEL_SCHEDULED_TASK: RiskLevel.LOW_RISK,

    # CONFIRMATION REQUIRED
    AssistantIntent.DELETE_FILE: RiskLevel.CONFIRMATION_REQUIRED,
    AssistantIntent.STOP_CONTROL: RiskLevel.CONFIRMATION_REQUIRED,
    AssistantIntent.CLOSE_BROWSER: RiskLevel.CONFIRMATION_REQUIRED,

    # HIGH RISK
    AssistantIntent.SYSTEM_LOCK: RiskLevel.HIGH_RISK,
    AssistantIntent.SYSTEM_SLEEP: RiskLevel.HIGH_RISK,
    AssistantIntent.SYSTEM_SHUTDOWN: RiskLevel.HIGH_RISK,
    AssistantIntent.SYSTEM_RESTART: RiskLevel.HIGH_RISK,

    # UNKNOWN
    AssistantIntent.UNKNOWN: RiskLevel.SAFE,
}


def get_default_risk_level(intent: AssistantIntent) -> RiskLevel:
    """
    Returns default RiskLevel for a given AssistantIntent.
    """
    return DEFAULT_RISK_MAPPING.get(intent, RiskLevel.SAFE)
