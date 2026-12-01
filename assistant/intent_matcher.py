"""
IntentMatcher Engine for Part 13 — Natural Language Intent Understanding.
Provides deterministic, rule-based natural language intent recognition with explainable confidence scores.
PURE PATTERN MATCHING ONLY — NO DIRECT OS OR SYSTEM EXECUTIONS.
"""

import re
from typing import Dict, List, NamedTuple, Optional, Tuple
from assistant.assistant_intent import AssistantIntent


class IntentMatchResult(NamedTuple):
    intent: AssistantIntent
    confidence: float
    matched_phrase: str
    clean_text: str


class IntentMatcher:
    """
    Deterministic rule-based Intent Matcher for natural language assistant inputs.
    """

    CONVERSATIONAL_PREFIXES: List[str] = [
        "hey control",
        "hey jarvis",
        "ok jarvis",
        "hello jarvis",
        "control",
        "jarvis",
        "hey",
        "please",
        "can you",
        "could you",
        "i want you to",
        "would you",
        "kindly",
        "for me",
    ]

    # Wake word alone patterns
    WAKE_WORD_PATTERNS: List[str] = [
        "hey control",
        "hey jarvis",
        "ok jarvis",
        "control",
        "jarvis",
    ]

    # Conversational phrases
    CONVERSATION_PATTERNS: List[str] = [
        r"^(?:hello|hi|hey|how are you|good morning|good afternoon|good evening)(?:\s+jarvis|\s+control)?$",
    ]

    def __init__(self) -> None:
        """Initialize IntentMatcher."""
        pass

    def normalize_text(self, raw_text: str) -> str:
        """
        Normalizes raw natural language text by lowercasing, stripping extra punctuation,
        and removing polite conversational prefixes.
        """
        if not raw_text:
            return ""

        text = raw_text.lower().strip()
        # Remove punctuation except hyphen, dot, underscore, space
        text = re.sub(r"[^\w\s.-]", "", text)
        text = re.sub(r"\s+", " ", text).strip()

        # Sort prefixes by descending length so multi-word prefixes match first
        sorted_prefixes = sorted(self.CONVERSATIONAL_PREFIXES, key=len, reverse=True)

        changed = True
        while changed:
            changed = False
            for prefix in sorted_prefixes:
                if text == prefix:
                    text = ""
                    changed = True
                    break
                if text.startswith(prefix + " "):
                    text = text[len(prefix) + 1 :].strip()
                    changed = True
                    break
                if text.endswith(" " + prefix):
                    text = text[: -len(prefix) - 1].strip()
                    changed = True
                    break

        return text.strip()

    def match(self, raw_text: str) -> IntentMatchResult:
        """
        Matches raw input text against intent patterns and returns an IntentMatchResult.

        Args:
            raw_text (str): Raw user text input.

        Returns:
            IntentMatchResult: (intent, confidence, matched_phrase, clean_text)
        """
        if not raw_text or not raw_text.strip():
            return IntentMatchResult(
                intent=AssistantIntent.NONE,
                confidence=0.0,
                matched_phrase="",
                clean_text="",
            )

        lower_raw = raw_text.lower().strip()
        clean = self.normalize_text(raw_text)

        # 1. Wake-word only check
        if lower_raw in self.WAKE_WORD_PATTERNS or clean in self.WAKE_WORD_PATTERNS or clean == "":
            if lower_raw in self.WAKE_WORD_PATTERNS or clean in self.WAKE_WORD_PATTERNS:
                return IntentMatchResult(
                    intent=AssistantIntent.NONE,
                    confidence=1.0,
                    matched_phrase=clean or lower_raw,
                    clean_text=clean,
                )
            return IntentMatchResult(
                intent=AssistantIntent.NONE,
                confidence=0.0,
                matched_phrase="",
                clean_text="",
            )

        # 2. Conversational check
        for pattern in self.CONVERSATION_PATTERNS:
            if re.match(pattern, clean) or re.match(pattern, lower_raw):
                return IntentMatchResult(
                    intent=AssistantIntent.CONVERSATION,
                    confidence=0.95,
                    matched_phrase=clean,
                    clean_text=clean,
                )

        # 3. Intent Pattern Matching Rules (Ordered by specificity)

        # PART 23 READ-ONLY SYSTEM INFORMATION INTENTS
        if re.search(r"\b(?:cpu usage|how much cpu|what is my cpu usage|check cpu)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_CPU_USAGE, 0.95, clean, clean)
        if re.search(r"\b(?:how much ram am i using|what is my ram usage|memory usage|ram usage|check ram usage)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_MEMORY_USAGE, 0.95, clean, clean)
        if re.search(r"\b(?:how much ram do i have|total ram|total memory|how much total memory)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_MEMORY_TOTAL, 0.95, clean, clean)
        if re.search(r"\b(?:free memory|available ram|how much ram is free|free ram)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_MEMORY_AVAILABLE, 0.95, clean, clean)
        if re.search(r"\b(?:battery|how much battery|battery percentage|battery status)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_BATTERY_STATUS, 0.95, clean, clean)
        if re.search(r"\b(?:how much storage|storage is left|disk usage|free storage|free disk)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_DISK_USAGE, 0.95, clean, clean)
        if re.search(r"\b(?:operating system|what os|os information|what system am i using)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_OS_INFORMATION, 0.95, clean, clean)
        if re.search(r"\b(?:computer name|hostname|name of this pc|device name)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_HOSTNAME, 0.95, clean, clean)
        if re.search(r"\b(?:cpu cores|how many cpu cores|number of cores|core count)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_CPU_CORE_COUNT, 0.95, clean, clean)
        if re.search(r"\b(?:active application|app is active|active window|currently active)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_ACTIVE_APPLICATION, 0.95, clean, clean)
        if re.search(r"\b(?:internet connected|network status|check internet|internet connection)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_NETWORK_STATUS, 0.95, clean, clean)
        if re.search(r"\b(?:what files are in|files in this folder|folder contents|list files in)\b", clean):
            return IntentMatchResult(AssistantIntent.GET_FOLDER_CONTENTS, 0.95, clean, clean)

        # STOP CONTROL
        if clean in ("stop", "stop control", "disable control", "pause control", "emergency stop"):
            return IntentMatchResult(AssistantIntent.STOP_CONTROL, 0.95, clean, clean)

        # SYSTEM OPERATIONS (High Risk)
        if re.search(r"\b(?:shutdown|turn off computer|power off)\b", clean):
            return IntentMatchResult(AssistantIntent.SYSTEM_SHUTDOWN, 0.95, clean, clean)
        if re.search(r"\b(?:restart|reboot)\b", clean):
            return IntentMatchResult(AssistantIntent.SYSTEM_RESTART, 0.95, clean, clean)
        if re.search(r"\b(?:sleep|suspend)\b", clean):
            return IntentMatchResult(AssistantIntent.SYSTEM_SLEEP, 0.95, clean, clean)
        if re.search(r"\b(?:lock|lock screen)\b", clean):
            return IntentMatchResult(AssistantIntent.SYSTEM_LOCK, 0.95, clean, clean)

        # RIGHT CLICK & CONTEXT MENU (Check before OPEN_APPLICATION)
        if clean in ("right click", "right-click", "open the context menu", "right-click here"):
            return IntentMatchResult(AssistantIntent.RIGHT_CLICK, 0.95, clean, clean)

        # SEARCH (Check before FIND_FILE to catch "find information about java")
        if re.match(r"^(?:search|look up|find information about|search the web for|google)\b", clean):
            return IntentMatchResult(AssistantIntent.SEARCH, 0.95, clean, clean)

        # RENAME FILE
        if re.match(r"^(?:rename|change file name|change the file name)\b", clean):
            return IntentMatchResult(AssistantIntent.RENAME_FILE, 0.95, clean, clean)

        # DELETE FILE
        if re.match(r"^(?:delete|remove)\s*(?:this\s+file|it|the\s+file|that|file)?\b", clean):
            return IntentMatchResult(AssistantIntent.DELETE_FILE, 0.95, clean, clean)

        # MOVE FILE
        if re.match(r"^(?:move|put)\b", clean):
            return IntentMatchResult(AssistantIntent.MOVE_FILE, 0.95, clean, clean)

        # CREATE FOLDER
        if re.match(r"^(?:create|make|add)\s+(?:a\s+)?(?:new\s+)?(?:folder|directory)\b", clean):
            return IntentMatchResult(AssistantIntent.CREATE_FOLDER, 0.95, clean, clean)

        # CREATE FILE
        if re.match(r"^(?:create|make|add)\s+(?:a\s+)?(?:new\s+)?file\b", clean):
            return IntentMatchResult(AssistantIntent.CREATE_FILE, 0.95, clean, clean)

        # FIND FILE
        if re.match(r"^(?:find|locate|search for file)\s+(.+)$", clean):
            return IntentMatchResult(AssistantIntent.FIND_FILE, 0.90, clean, clean)

        # OPEN FILE
        if re.match(r"^(?:open|view)\s+(?:this\s+file|the\s+current\s+document|this\s+document|the\s+file)\b", clean) or (
            re.match(r"^(?:open|view)\s+(.+)$", clean) and re.search(r"\.(pdf|doc|docx|txt|csv|png|jpg|jpeg|py|json|html|md)\b", clean)
        ):
            return IntentMatchResult(AssistantIntent.OPEN_FILE, 0.95, clean, clean)

        # OPEN / LAUNCH APPLICATION
        if re.match(r"^(?:open|launch|start|run)\s+(?:application\s+|app\s+)?([a-zA-Z0-9_\s.-]+)$", clean):
            m = re.match(r"^(?:open|launch|start|run)\s+(?:application\s+|app\s+)?([a-zA-Z0-9_\s.-]+)$", clean)
            target_app = m.group(1).strip()
            if target_app not in ("file", "this file", "the current document", "this document"):
                return IntentMatchResult(AssistantIntent.OPEN_APPLICATION, 0.95, clean, clean)

        # CLOSE APPLICATION
        if re.match(r"^(?:close|quit|exit|terminate)\s+(?:application\s+|app\s+)?([a-zA-Z0-9_\s.-]+)$", clean):
            return IntentMatchResult(AssistantIntent.CLOSE_APPLICATION, 0.95, clean, clean)

        # DOWNLOAD
        if re.match(r"^(?:download|download this|download this file|download the current file|download this document)\b", clean):
            return IntentMatchResult(AssistantIntent.DOWNLOAD, 0.95, clean, clean)

        # SCREENSHOT
        if clean in ("take a screenshot", "capture my screen", "take a screenshot of the screen", "screenshot", "screen shot", "capture screen"):
            return IntentMatchResult(AssistantIntent.TAKE_SCREENSHOT, 0.95, clean, clean)
        if "screenshot" in clean or "capture screen" in clean:
            return IntentMatchResult(AssistantIntent.TAKE_SCREENSHOT, 0.85, clean, clean)

        # SCROLL DOWN / UP
        if clean in ("scroll down", "scroll downward", "move down", "page down", "down"):
            return IntentMatchResult(AssistantIntent.SCROLL_DOWN, 0.95, clean, clean)
        if clean in ("scroll up", "scroll upward", "move up", "page up", "up"):
            return IntentMatchResult(AssistantIntent.SCROLL_UP, 0.95, clean, clean)

        # COPY / PASTE TEXT
        if clean in ("copy", "copy this", "copy the selected text", "copy the text") or clean.startswith("copy "):
            return IntentMatchResult(AssistantIntent.COPY_TEXT, 0.95, clean, clean)
        if clean in ("paste", "paste this", "paste the copied text") or clean.startswith("paste "):
            return IntentMatchResult(AssistantIntent.PASTE_TEXT, 0.95, clean, clean)

        # MOUSE CLICKS
        if clean in ("double click", "double-click", "double click here", "double-click here"):
            return IntentMatchResult(AssistantIntent.DOUBLE_CLICK, 0.95, clean, clean)
        if clean in ("click", "left click", "click here"):
            return IntentMatchResult(AssistantIntent.CLICK, 0.95, clean, clean)

        # NAVIGATION
        if clean in ("go back", "take me back", "previous page", "back"):
            return IntentMatchResult(AssistantIntent.GO_BACK, 0.95, clean, clean)
        if clean in ("go forward", "next page", "forward"):
            return IntentMatchResult(AssistantIntent.GO_FORWARD, 0.95, clean, clean)
        if clean in ("refresh", "reload the page", "reload"):
            return IntentMatchResult(AssistantIntent.REFRESH, 0.95, clean, clean)

        # MEDIA CONTROLS
        if clean in ("play", "play the music", "play music"):
            return IntentMatchResult(AssistantIntent.PLAY_MEDIA, 0.95, clean, clean)
        if clean in ("pause", "pause the music", "pause music"):
            return IntentMatchResult(AssistantIntent.PAUSE_MEDIA, 0.95, clean, clean)
        if clean in ("resume", "resume music", "resume playback"):
            return IntentMatchResult(AssistantIntent.RESUME_MEDIA, 0.95, clean, clean)

        # VOLUME CONTROLS
        if clean in ("increase volume", "turn up volume", "volume up"):
            return IntentMatchResult(AssistantIntent.VOLUME_UP, 0.95, clean, clean)
        if clean in ("decrease volume", "turn down volume", "volume down"):
            return IntentMatchResult(AssistantIntent.VOLUME_DOWN, 0.95, clean, clean)
        if clean == "mute":
            return IntentMatchResult(AssistantIntent.MUTE, 0.95, clean, clean)
        if clean == "unmute":
            return IntentMatchResult(AssistantIntent.UNMUTE, 0.95, clean, clean)

        # Weak/partial pattern matching for broader verbs
        if "download" in clean:
            return IntentMatchResult(AssistantIntent.DOWNLOAD, 0.85, clean, clean)
        if "search" in clean:
            return IntentMatchResult(AssistantIntent.SEARCH, 0.85, clean, clean)

        # Unknown / Ambiguous commands
        return IntentMatchResult(
            intent=AssistantIntent.UNKNOWN,
            confidence=0.0,
            matched_phrase="",
            clean_text=clean,
        )
