"""
RiskClassifier Engine for Part 13 — Natural Language Intent Understanding.
Classifies user assistant intents into four risk categories: SAFE, LOW_RISK, CONFIRMATION_REQUIRED, HIGH_RISK.
Enforces safety rules without executing OS or system commands.
PURE CLASSIFICATION ONLY — NO DIRECT OS CALLS, PYAUTOGUI, OR SUBPROCESS.
"""

from typing import Any, Dict, Optional
from assistant.assistant_intent import AssistantIntent, RiskLevel


class RiskClassifier:
    """
    Classifies natural language assistant intents into structured safety risk levels.
    """

    INTENT_RISK_MAP: Dict[AssistantIntent, RiskLevel] = {
        # SAFE
        AssistantIntent.NONE: RiskLevel.SAFE,
        AssistantIntent.CONVERSATION: RiskLevel.SAFE,
        AssistantIntent.SEARCH: RiskLevel.SAFE,
        AssistantIntent.SCROLL_UP: RiskLevel.SAFE,
        AssistantIntent.SCROLL_DOWN: RiskLevel.SAFE,
        AssistantIntent.PLAY_MEDIA: RiskLevel.SAFE,
        AssistantIntent.PAUSE_MEDIA: RiskLevel.SAFE,
        AssistantIntent.RESUME_MEDIA: RiskLevel.SAFE,
        AssistantIntent.NEXT_MEDIA: RiskLevel.SAFE,
        AssistantIntent.PREVIOUS_MEDIA: RiskLevel.SAFE,
        AssistantIntent.VOLUME_UP: RiskLevel.SAFE,
        AssistantIntent.VOLUME_DOWN: RiskLevel.SAFE,
        AssistantIntent.MUTE: RiskLevel.SAFE,
        AssistantIntent.UNMUTE: RiskLevel.SAFE,

        # LOW_RISK
        AssistantIntent.CLICK: RiskLevel.LOW_RISK,
        AssistantIntent.RIGHT_CLICK: RiskLevel.LOW_RISK,
        AssistantIntent.DOUBLE_CLICK: RiskLevel.LOW_RISK,
        AssistantIntent.COPY_TEXT: RiskLevel.LOW_RISK,
        AssistantIntent.PASTE_TEXT: RiskLevel.LOW_RISK,
        AssistantIntent.SELECT_TEXT: RiskLevel.LOW_RISK,
        AssistantIntent.SELECT_ALL: RiskLevel.LOW_RISK,
        AssistantIntent.UNDO: RiskLevel.LOW_RISK,
        AssistantIntent.REDO: RiskLevel.LOW_RISK,
        AssistantIntent.OPEN_APPLICATION: RiskLevel.LOW_RISK,
        AssistantIntent.SWITCH_APPLICATION: RiskLevel.LOW_RISK,
        AssistantIntent.REFRESH: RiskLevel.LOW_RISK,
        AssistantIntent.GO_BACK: RiskLevel.LOW_RISK,
        AssistantIntent.GO_FORWARD: RiskLevel.LOW_RISK,
        AssistantIntent.TAKE_SCREENSHOT: RiskLevel.LOW_RISK,
        AssistantIntent.TYPE_TEXT: RiskLevel.LOW_RISK,
        AssistantIntent.OPEN_FILE: RiskLevel.LOW_RISK,
        AssistantIntent.FIND_FILE: RiskLevel.LOW_RISK,
        AssistantIntent.BRIGHTNESS_UP: RiskLevel.LOW_RISK,
        AssistantIntent.BRIGHTNESS_DOWN: RiskLevel.LOW_RISK,

        # CONFIRMATION_REQUIRED
        AssistantIntent.DOWNLOAD: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.UPLOAD: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.MOVE_FILE: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.RENAME_FILE: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.CREATE_FOLDER: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.CREATE_FILE: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.CLOSE_APPLICATION: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.DELETE_FILE: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.COPY_FILE: RiskLevel.CONFIRMATION_REQUIRED,
        AssistantIntent.STOP_CONTROL: RiskLevel.CONFIRMATION_REQUIRED,

        # HIGH_RISK
        AssistantIntent.SYSTEM_SHUTDOWN: RiskLevel.HIGH_RISK,
        AssistantIntent.SYSTEM_RESTART: RiskLevel.HIGH_RISK,
        AssistantIntent.SYSTEM_SLEEP: RiskLevel.HIGH_RISK,
        AssistantIntent.SYSTEM_LOCK: RiskLevel.HIGH_RISK,

        # UNKNOWN
        AssistantIntent.UNKNOWN: RiskLevel.SAFE,
    }

    def classify(
        self, intent: AssistantIntent, parameters: Optional[Dict[str, Any]] = None
    ) -> RiskLevel:
        """
        Returns the RiskLevel for a given AssistantIntent and optional parameters.
        """
        if not isinstance(intent, AssistantIntent):
            return RiskLevel.SAFE

        # Check for parameter-based destructive flags (e.g. format, force delete)
        if parameters:
            if parameters.get("destructive") or parameters.get("force"):
                return RiskLevel.HIGH_RISK

        return self.INTENT_RISK_MAP.get(intent, RiskLevel.SAFE)

    def requires_confirmation(self, risk_level: RiskLevel) -> bool:
        """
        Determines whether a command with the given risk level requires confirmation.
        """
        return risk_level in (RiskLevel.CONFIRMATION_REQUIRED, RiskLevel.HIGH_RISK)

    def is_safe(self, risk_level: RiskLevel, intent: AssistantIntent) -> bool:
        """
        Determines whether execution is considered safe without user intervention.
        UNRESOLVED/UNKNOWN intents or HIGH_RISK operations are not safe to auto-execute.
        """
        if intent == AssistantIntent.UNKNOWN:
            return False
        return risk_level != RiskLevel.HIGH_RISK
