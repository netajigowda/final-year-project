"""
AssistantCore Engine for Part 11 — JARVIS Assistant Core Foundation.
Converts natural-language text and low-level VoiceCommand inputs into structured AssistantRequest objects.
Uses safe, deterministic pattern matching, polite prefix stripping, parameter extraction,
context reference mapping, multi-step detection, and risk classification.
PURE SEMANTIC RESOLUTION ONLY — NO DIRECT OS EXECUTION, SUBPROCESS, OR PYAUTOGUI IMPORTS.
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from assistant.assistant_intent import AssistantIntent, RiskLevel, get_default_risk_level
from assistant.assistant_request import AssistantRequest
from assistant.context_resolver import ContextResolver
from assistant.conversation_memory import ConversationMemory
from assistant.natural_language_parser import NaturalLanguageParser
from utils.logger import logger
from voice.voice_command import VoiceCommand, VoiceCommandType


class AssistantCore:
    """
    JARVIS Assistant Core Natural Language Resolution Engine.
    Translates user text in English (and future languages) into structured AssistantRequest models.
    """

    # Conversational polite prefixes to strip during text normalization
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

    # Context reference tokens mapping to target structures
    CONTEXT_REFERENCES: Dict[str, Tuple[str, str]] = {
        "this file": ("CURRENT_ITEM", "this file"),
        "the selected file": ("CURRENT_ITEM", "the selected file"),
        "the current file": ("CURRENT_ITEM", "the current file"),
        "the current page": ("CURRENT_ITEM", "the current page"),
        "this pdf": ("CURRENT_ITEM", "this pdf"),
        "this doc": ("CURRENT_ITEM", "this doc"),
        "this": ("CURRENT_ITEM", "this"),
        "here": ("CURRENT_ITEM", "here"),
        "it": ("PREVIOUS_RESULT", "it"),
        "that": ("PREVIOUS_RESULT", "that"),
        "there": ("PREVIOUS_RESULT", "there"),
    }

    # VoiceCommandType to AssistantIntent Direct Mapping
    VOICE_COMMAND_MAPPING: Dict[VoiceCommandType, AssistantIntent] = {
        VoiceCommandType.NONE: AssistantIntent.NONE,
        VoiceCommandType.LEFT_CLICK: AssistantIntent.CLICK,
        VoiceCommandType.RIGHT_CLICK: AssistantIntent.RIGHT_CLICK,
        VoiceCommandType.DOUBLE_CLICK: AssistantIntent.DOUBLE_CLICK,
        VoiceCommandType.SCROLL_UP: AssistantIntent.SCROLL_UP,
        VoiceCommandType.SCROLL_DOWN: AssistantIntent.SCROLL_DOWN,
        VoiceCommandType.COPY: AssistantIntent.COPY_TEXT,
        VoiceCommandType.PASTE: AssistantIntent.PASTE_TEXT,
        VoiceCommandType.MOVE_CURSOR: AssistantIntent.TYPE_TEXT,
        VoiceCommandType.SEARCH: AssistantIntent.SEARCH,
        VoiceCommandType.STOP_CONTROL: AssistantIntent.STOP_CONTROL,
        VoiceCommandType.UNKNOWN: AssistantIntent.UNKNOWN,
    }

    def __init__(self, default_language: str = "en", max_history: int = 20) -> None:
        """
        Initialize AssistantCore engine with parser, conversation memory, and context resolver.
        """
        self.default_language = default_language
        self.parser = NaturalLanguageParser(default_language=default_language)
        self.memory = ConversationMemory(max_history=max_history)
        self.resolver = ContextResolver()
        logger.info(f"AssistantCore initialized | default_language='{self.default_language}'")

    def clear_context(self) -> None:
        """Clears active symbolic context."""
        self.resolver.clear_context()

    def clear_history(self) -> None:
        """Clears conversation memory history."""
        self.memory.clear_history()

    def reset(self) -> None:
        """Resets active context and conversation memory history."""
        self.resolver.reset(self.memory)

    @classmethod
    def normalize_text(cls, raw_text: str) -> str:
        """
        Normalizes raw natural language text by lowercasing, stripping punctuation,
        and removing conversational polite prefixes.
        """
        if not raw_text:
            return ""

        text = raw_text.lower().strip()
        # Remove punctuation except spaces, dashes, and dots in filenames
        text = re.sub(r"[^\w\s.-]", "", text)
        text = re.sub(r"\s+", " ", text).strip()

        # Sort prefixes by descending length so multi-word prefixes match first
        sorted_prefixes = sorted(cls.CONVERSATIONAL_PREFIXES, key=len, reverse=True)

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

    def _extract_context_reference(self, text: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Extracts context reference token and target mapping from normalized text.
        Returns (target, context_reference).
        """
        sorted_refs = sorted(self.CONTEXT_REFERENCES.keys(), key=len, reverse=True)
        for ref_phrase in sorted_refs:
            # Match whole word pattern for reference phrase
            pattern = r"\b" + re.escape(ref_phrase) + r"\b"
            if re.search(pattern, text):
                target_code, ref_str = self.CONTEXT_REFERENCES[ref_phrase]
                return target_code, ref_str
        return None, None

    def _detect_multi_step(self, raw_text: str, language: str) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Detects whether natural-language text contains multiple action clauses separated by conjunctions.
        Returns (is_multi_step, steps_preview).
        """
        if not raw_text or not raw_text.strip():
            return False, []

        norm = raw_text.lower().strip()
        connectors = [" and then ", " then ", " and "]

        for conn in connectors:
            if conn in norm:
                parts = norm.split(conn)
                cleaned_parts = [p.strip() for p in parts if p.strip()]
                if len(cleaned_parts) >= 2:
                    steps: List[Dict[str, Any]] = []
                    valid_steps = 0
                    for idx, part_text in enumerate(cleaned_parts, start=1):
                        single_req = self._parse_single_clause(part_text, raw_text, language)
                        if single_req.intent != AssistantIntent.UNKNOWN:
                            valid_steps += 1
                        steps.append(
                            {
                                "step": idx,
                                "intent": str(single_req.intent),
                                "target": single_req.target,
                                "parameters": single_req.parameters,
                                "clause_text": part_text,
                            }
                        )

                    if valid_steps >= 2:
                        return True, steps

        return False, []

    def _parse_single_clause(self, norm_text: str, raw_text: str, language: str) -> AssistantRequest:
        """
        Parses a single normalized clause into an AssistantRequest.
        """
        clean_norm = self.normalize_text(norm_text)
        target, ctx_ref = self.extract_context_target(clean_norm)

        # 1. APPLICATION CONTROL
        # Open Application
        m_open_app = re.match(r"^(?:open|launch|run)\s+(?:application\s+|app\s+)?(.+)$", clean_norm)
        if m_open_app:
            app_name = m_open_app.group(1).strip().title()
            return AssistantRequest(
                intent=AssistantIntent.OPEN_APPLICATION,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=app_name,
                parameters={"application": app_name},
                context_reference=ctx_ref,
            )

        # Close Application
        m_close_app = re.match(r"^(?:close|quit|exit|terminate)\s+(?:application\s+|app\s+)?(.+)$", clean_norm)
        if m_close_app:
            app_name = m_close_app.group(1).strip().title()
            return AssistantRequest(
                intent=AssistantIntent.CLOSE_APPLICATION,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=app_name,
                parameters={"application": app_name},
                context_reference=ctx_ref,
            )

        # 2. FILE FINDING INTENTS
        m_find_file = re.match(r"^(?:find|locate|search file|search for file)\s+(.+)$", clean_norm)
        if m_find_file:
            query = m_find_file.group(1).strip()
            return AssistantRequest(
                intent=AssistantIntent.FIND_FILE,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.90,
                target=query,
                parameters={"query": query},
                context_reference=ctx_ref,
            )

        # 3. SEARCH
        m_search = re.match(r"^(?:search|google)\s+(?:for\s+)?(.+)$", clean_norm)
        if m_search:
            query_str = m_search.group(1).strip()
            return AssistantRequest(
                intent=AssistantIntent.SEARCH,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                parameters={"query": query_str},
                context_reference=ctx_ref,
            )

        # 4. FILE SYSTEM INTENTS
        # Create Folder
        m_mkdir = re.match(
            r"^(?:create|make|add)\s+(?:a\s+)?(?:new\s+)?(?:folder|directory)\s+(?:called|named|with name\s+)?(.+)$",
            clean_norm,
        )
        if m_mkdir:
            folder_name = m_mkdir.group(1).strip()
            return AssistantRequest(
                intent=AssistantIntent.CREATE_FOLDER,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=folder_name,
                parameters={"name": folder_name},
                context_reference=ctx_ref,
            )

        # Create File
        m_mkfile = re.match(
            r"^(?:create|make|add)\s+(?:a\s+)?(?:new\s+)?file\s+(?:called|named|with name\s+)?(.+)$",
            clean_norm,
        )
        if m_mkfile:
            file_name = m_mkfile.group(1).strip()
            return AssistantRequest(
                intent=AssistantIntent.CREATE_FILE,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=file_name,
                parameters={"name": file_name},
                context_reference=ctx_ref,
            )

        # Rename File
        m_rename = re.match(
            r"^(?:rename)\s+(?:this\s+file|it|the\s+file|that)?\s*(?:to|as)\s+(.+)$",
            clean_norm,
        )
        if m_rename:
            new_name = m_rename.group(1).strip()
            req_target = target if target else "CURRENT_ITEM"
            return AssistantRequest(
                intent=AssistantIntent.RENAME_FILE,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=req_target,
                parameters={"new_name": new_name, "target": req_target},
                context_reference=ctx_ref if ctx_ref else "this file",
            )

        # Move File
        m_move = re.match(r"^(?:move)\s+(?:it|this|that|this file)?\s*(?:to)\s+(.+)$", clean_norm)
        if m_move:
            dest = m_move.group(1).strip()
            req_target = target if target else "PREVIOUS_RESULT"
            return AssistantRequest(
                intent=AssistantIntent.MOVE_FILE,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=req_target,
                parameters={"destination": dest, "target": req_target},
                context_reference=ctx_ref if ctx_ref else "it",
            )

        # Download Intent
        if clean_norm.startswith("download") or "download this" in clean_norm or "download file" in clean_norm:
            req_target = target if target else "CURRENT_ITEM"
            params: Dict[str, Any] = {"target": req_target}
            if "pdf" in clean_norm:
                params["file_type"] = "PDF"
            elif "image" in clean_norm or "picture" in clean_norm:
                params["file_type"] = "IMAGE"
            return AssistantRequest(
                intent=AssistantIntent.DOWNLOAD,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=req_target,
                parameters=params,
                context_reference=ctx_ref if ctx_ref else "this",
            )

        # Delete File Intent
        if clean_norm.startswith("delete") or clean_norm.startswith("remove"):
            req_target = target if target else "CURRENT_ITEM"
            return AssistantRequest(
                intent=AssistantIntent.DELETE_FILE,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=req_target,
                parameters={"target": req_target},
                requires_confirmation=True,
                risk_level=RiskLevel.CONFIRMATION_REQUIRED,
                context_reference=ctx_ref if ctx_ref else "this file",
            )

        # 5. SCREEN & SYSTEM OPERATIONS
        # Take Screenshot
        if "screenshot" in clean_norm or "capture screen" in clean_norm or "screen shot" in clean_norm:
            return AssistantRequest(
                intent=AssistantIntent.TAKE_SCREENSHOT,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
            )

        # Scroll Down / Up
        if clean_norm in ("scroll down", "move page down", "page down", "down"):
            return AssistantRequest(
                intent=AssistantIntent.SCROLL_DOWN,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=1.0,
            )

        if clean_norm in ("scroll up", "move page up", "page up", "up"):
            return AssistantRequest(
                intent=AssistantIntent.SCROLL_UP,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=1.0,
            )

        # Copy & Paste
        if clean_norm.startswith("copy"):
            req_target = target if target else "CURRENT_ITEM"
            return AssistantRequest(
                intent=AssistantIntent.COPY_TEXT,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=req_target,
                context_reference=ctx_ref,
            )

        if clean_norm.startswith("paste"):
            req_target = target if target else "PREVIOUS_RESULT"
            return AssistantRequest(
                intent=AssistantIntent.PASTE_TEXT,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                target=req_target,
                context_reference=ctx_ref,
            )

        # Click
        if clean_norm in ("click", "left click", "press mouse"):
            return AssistantRequest(
                intent=AssistantIntent.CLICK,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=1.0,
            )

        # 6. HIGH RISK SYSTEM STATE CONTROLS
        if "shutdown" in clean_norm or "turn off computer" in clean_norm or "power off" in clean_norm:
            return AssistantRequest(
                intent=AssistantIntent.SYSTEM_SHUTDOWN,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                requires_confirmation=True,
                risk_level=RiskLevel.HIGH_RISK,
                is_safe=False,
            )

        if "restart" in clean_norm or "reboot" in clean_norm:
            return AssistantRequest(
                intent=AssistantIntent.SYSTEM_RESTART,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                requires_confirmation=True,
                risk_level=RiskLevel.HIGH_RISK,
                is_safe=False,
            )

        if "sleep" in clean_norm or "suspend" in clean_norm:
            return AssistantRequest(
                intent=AssistantIntent.SYSTEM_SLEEP,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                requires_confirmation=True,
                risk_level=RiskLevel.HIGH_RISK,
                is_safe=False,
            )

        if "lock" in clean_norm or "lock screen" in clean_norm:
            return AssistantRequest(
                intent=AssistantIntent.SYSTEM_LOCK,
                original_text=raw_text,
                normalized_text=clean_norm,
                language=language,
                confidence=0.95,
                requires_confirmation=True,
                risk_level=RiskLevel.HIGH_RISK,
                is_safe=False,
            )

        # 7. UNKNOWN / AMBIGUOUS REQUEST
        return AssistantRequest(
            intent=AssistantIntent.UNKNOWN,
            original_text=raw_text,
            normalized_text=clean_norm,
            language=language,
            confidence=0.0,
            is_safe=False,
            parameters={},
        )

    def extract_context_target(self, text: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Public helper to extract context target code and reference token.
        """
        return self._extract_context_reference(text)

    def parse_request(
        self, raw_text: str, language: str = "en", timestamp: Optional[float] = None
    ) -> AssistantRequest:
        """
        Main entry point. Converts natural-language text into structured, context-enriched AssistantRequest.

        Args:
            raw_text (str): Natural language user command.
            language (str): ISO language code (e.g. 'en', 'te', 'hi').
            timestamp (Optional[float]): Custom timestamp for deterministic testing.

        Returns:
            AssistantRequest: Context-enriched structured request representation.
        """
        parsed_req = self.parser.parse(raw_text, language=language)
        resolved_req = self.resolver.resolve(parsed_req, memory=self.memory, timestamp=timestamp)
        is_succ = not resolved_req.requires_clarification and resolved_req.intent != AssistantIntent.UNKNOWN
        self.memory.add_turn(resolved_req, success=is_succ)
        return resolved_req

    def from_voice_command(self, voice_command: Optional[VoiceCommand]) -> AssistantRequest:
        """
        Backward compatibility helper converting Part 4 VoiceCommand into an AssistantRequest.

        Args:
            voice_command (Optional[VoiceCommand]): VoiceCommand from existing voice pipeline.

        Returns:
            AssistantRequest: Structured AssistantRequest model.
        """
        if not voice_command:
            return AssistantRequest(
                intent=AssistantIntent.NONE,
                original_text="",
                normalized_text="",
                confidence=0.0,
                is_safe=False,
            )

        raw_text = voice_command.raw_text or voice_command.normalized_text or ""
        norm_text = voice_command.normalized_text or self.normalize_text(raw_text)

        mapped_intent = self.VOICE_COMMAND_MAPPING.get(
            voice_command.command_type, AssistantIntent.UNKNOWN
        )

        params: Dict[str, Any] = {}
        if voice_command.query:
            params["query"] = voice_command.query

        target, ctx_ref = self.extract_context_target(norm_text)

        return AssistantRequest(
            intent=mapped_intent,
            original_text=raw_text,
            normalized_text=norm_text,
            confidence=voice_command.confidence if voice_command.is_recognized else 0.0,
            target=target,
            parameters=params,
            context_reference=ctx_ref,
            is_safe=voice_command.is_recognized and mapped_intent != AssistantIntent.UNKNOWN,
        )
