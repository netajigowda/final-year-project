"""
ContextResolver Engine for Part 14 — Context + Conversation Memory.
Maintains active symbolic context state, resolves pronouns and contextual references,
manages context expiration, updates context items, and handles context clearing without executing OS actions.
PURE SEMANTIC CONTEXT RESOLUTION ONLY — NO PYAUTOGUI, SUBPROCESS, OR OS EXECUTIONS.
"""

import time
from typing import Any, Dict, Optional, Tuple
from assistant.assistant_intent import AssistantIntent
from assistant.assistant_request import AssistantRequest
from assistant.conversation_memory import ConversationMemory, ConversationTurn
from context.context_manager import ContextManager
from utils.logger import logger


class ContextResolver:
    """
    Context Resolver Engine for JARVIS Assistant.
    Resolves symbolic pronouns ('it', 'this', 'that', 'the file', 'the application') against active context
    and conversation memory history.
    """

    TRANSIENT_KEYS = {
        "CURRENT_ITEM",
        "CURRENT_FILE",
        "CURRENT_DOCUMENT",
        "CURRENT_PAGE",
        "SELECTED_TEXT",
        "PREVIOUS_RESULT",
        "FIRST_RESULT",
        "SECOND_RESULT",
    }

    def __init__(
        self,
        context_manager: Optional[ContextManager] = None,
        context_timeout_seconds: float = 30.0,
    ) -> None:
        """
        Initialize ContextResolver.

        Args:
            context_manager (Optional[ContextManager]): Integrated ContextManager from Part 5.
            context_timeout_seconds (float): Expiration timeout for transient references.
        """
        self.context_manager = context_manager if context_manager else ContextManager()
        self.context_timeout_seconds: float = float(context_timeout_seconds)
        self._symbolic_context: Dict[str, Dict[str, Any]] = {}
        logger.info(f"ContextResolver initialized | timeout={self.context_timeout_seconds}s")

    def clear_context(self) -> None:
        """
        Clears all active symbolic context entries without erasing conversation memory history.
        """
        self._symbolic_context.clear()
        if self.context_manager:
            self.context_manager.reset()
        logger.info("ContextResolver active symbolic context cleared.")

    def reset(self, conversation_memory: Optional[ConversationMemory] = None) -> None:
        """
        Resets active symbolic context and optional conversation memory history.
        """
        self.clear_context()
        if conversation_memory:
            conversation_memory.clear_history()
        logger.info("ContextResolver and ConversationMemory fully reset.")

    def is_expired(self, context_entry: Optional[Dict[str, Any]], current_time: float) -> bool:
        """
        Determines whether a symbolic context entry has expired based on current_time.
        """
        if not context_entry:
            return True
        ts = context_entry.get("timestamp", 0.0)
        if ts <= 0.0:
            return True
        return (current_time - ts) > self.context_timeout_seconds

    def update_context(
        self, request: AssistantRequest, timestamp: Optional[float] = None
    ) -> None:
        """
        Updates active symbolic context based on a processed AssistantRequest.

        Args:
            request (AssistantRequest): Structured AssistantRequest.
            timestamp (Optional[float]): Timestamp for state tracking.
        """
        now = timestamp if timestamp is not None else (request.timestamp or time.time())

        # OPEN_APPLICATION / SWITCH_APPLICATION
        if request.intent in (AssistantIntent.OPEN_APPLICATION, AssistantIntent.SWITCH_APPLICATION):
            app_val = request.parameters.get("application") or request.target
            if app_val and app_val not in ("FIRST_RESULT", "SECOND_RESULT", "The First Result", "The Second Result"):
                self._symbolic_context["CURRENT_APPLICATION"] = {
                    "value": app_val,
                    "timestamp": now,
                }

        # OPEN_FILE / FIND_FILE
        elif request.intent in (AssistantIntent.OPEN_FILE, AssistantIntent.FIND_FILE):
            file_val = request.parameters.get("file_name") or request.parameters.get("query") or request.target
            if file_val:
                self._symbolic_context["CURRENT_FILE"] = {
                    "value": file_val,
                    "timestamp": now,
                }
                self._symbolic_context["CURRENT_DOCUMENT"] = {
                    "value": file_val,
                    "timestamp": now,
                }

        # SEARCH
        elif request.intent == AssistantIntent.SEARCH:
            query_val = request.parameters.get("query")
            if query_val:
                self._symbolic_context["PREVIOUS_RESULT"] = {
                    "value": query_val,
                    "timestamp": now,
                }

        # DOWNLOAD
        elif request.intent == AssistantIntent.DOWNLOAD:
            item_val = request.parameters.get("file_name") or request.target or "CURRENT_ITEM"
            self._symbolic_context["CURRENT_ITEM"] = {
                "value": item_val,
                "timestamp": now,
            }

        # CREATE_FOLDER / CREATE_FILE
        elif request.intent in (AssistantIntent.CREATE_FOLDER, AssistantIntent.CREATE_FILE):
            item_val = request.parameters.get("folder_name") or request.parameters.get("file_name") or request.target
            if item_val:
                self._symbolic_context["CURRENT_ITEM"] = {
                    "value": item_val,
                    "timestamp": now,
                }

        # SELECT_TEXT
        elif request.intent in (AssistantIntent.SELECT_TEXT, AssistantIntent.COPY_TEXT):
            sel_val = request.parameters.get("selected_text") or request.target or "SELECTED_TEXT"
            self._symbolic_context["SELECTED_TEXT"] = {
                "value": sel_val,
                "timestamp": now,
            }

        # Multi-step preview context updates
        if request.is_multi_step and request.steps_preview:
            for step in request.steps_preview:
                s_intent_str = step.get("intent")
                s_target = step.get("target")
                s_params = step.get("parameters", {})
                if s_intent_str == "OPEN_APPLICATION" and s_params.get("application"):
                    self._symbolic_context["CURRENT_APPLICATION"] = {
                        "value": s_params.get("application"),
                        "timestamp": now,
                    }
                elif s_intent_str == "SEARCH" and s_params.get("query"):
                    self._symbolic_context["PREVIOUS_RESULT"] = {
                        "value": s_params.get("query"),
                        "timestamp": now,
                    }

    def resolve(
        self,
        request: AssistantRequest,
        memory: Optional[ConversationMemory] = None,
        timestamp: Optional[float] = None,
    ) -> AssistantRequest:
        """
        Enriches an AssistantRequest by resolving pronouns and contextual references
        against active symbolic context and conversation memory.

        Args:
            request (AssistantRequest): Input AssistantRequest.
            memory (Optional[ConversationMemory]): Conversation memory history.
            timestamp (Optional[float]): Custom timestamp for expiration checks.

        Returns:
            AssistantRequest: Enriched AssistantRequest model.
        """
        now = timestamp if timestamp is not None else (request.timestamp or time.time())
        clean_text = request.normalized_text.lower().strip() if request.normalized_text else ""
        ctx_ref = request.context_reference

        # Handle explicit result references: FIRST_RESULT, SECOND_RESULT
        if "first result" in clean_text:
            request.target = "FIRST_RESULT"
            request.resolved_reference = "FIRST_RESULT"
            request.requires_clarification = False
            if "application" in request.parameters and request.parameters["application"] in ("The First Result", "first result"):
                request.parameters.pop("application", None)
            return request

        if "second result" in clean_text:
            request.target = "SECOND_RESULT"
            request.resolved_reference = "SECOND_RESULT"
            request.requires_clarification = False
            if "application" in request.parameters and request.parameters["application"] in ("The Second Result", "second result"):
                request.parameters.pop("application", None)
            return request

        # If request already has no pronoun/context reference, simply update context & return
        if not ctx_ref and not request.requires_clarification:
            # Check if intent is CLOSE_APPLICATION without explicit app parameter e.g. "close it"
            if request.intent in (AssistantIntent.CLOSE_APPLICATION, AssistantIntent.SWITCH_APPLICATION):
                app_ctx = self._symbolic_context.get("CURRENT_APPLICATION")
                if app_ctx and not self.is_expired(app_ctx, now):
                    request.target = "CURRENT_APPLICATION"
                    request.resolved_reference = app_ctx["value"]
                    request.parameters["application"] = app_ctx["value"]
                    request.requires_clarification = False
            self.update_context(request, now)
            return request

        # 1. APPLICATION INTENTS (CLOSE / SWITCH)
        if request.intent in (AssistantIntent.CLOSE_APPLICATION, AssistantIntent.SWITCH_APPLICATION):
            app_ctx = self._symbolic_context.get("CURRENT_APPLICATION")
            if app_ctx and not self.is_expired(app_ctx, now):
                request.target = "CURRENT_APPLICATION"
                request.resolved_reference = app_ctx["value"]
                request.parameters["application"] = app_ctx["value"]
                request.requires_clarification = False
            elif app_ctx and self.is_expired(app_ctx, now):
                request.requires_clarification = True
                request.resolved_reference = None
            else:
                # Check memory for last OPEN_APPLICATION turn
                last_open_turn = memory.get_last_turn_with_intent(AssistantIntent.OPEN_APPLICATION) if memory else None
                if last_open_turn and last_open_turn.target:
                    request.target = "CURRENT_APPLICATION"
                    request.resolved_reference = last_open_turn.target
                    request.parameters["application"] = last_open_turn.target
                    request.requires_clarification = False
                else:
                    request.requires_clarification = True
                    request.resolved_reference = None

            self.update_context(request, now)
            return request

        # 2. FILE INTENTS (RENAME_FILE, MOVE_FILE, OPEN_FILE, DELETE_FILE, COPY_FILE)
        if request.intent in (
            AssistantIntent.RENAME_FILE,
            AssistantIntent.MOVE_FILE,
            AssistantIntent.OPEN_FILE,
            AssistantIntent.DELETE_FILE,
            AssistantIntent.COPY_FILE,
        ):
            file_ctx = self._symbolic_context.get("CURRENT_FILE") or self._symbolic_context.get("CURRENT_DOCUMENT") or self._symbolic_context.get("CURRENT_ITEM")
            
            if file_ctx and not self.is_expired(file_ctx, now):
                ref_val = file_ctx["value"]
                # Determine target code based on reference
                if "document" in (ctx_ref or ""):
                    request.target = "CURRENT_DOCUMENT"
                elif "file" in (ctx_ref or "") or (ctx_ref in ("it", "this", "that") and "CURRENT_FILE" in self._symbolic_context):
                    request.target = "CURRENT_FILE"
                else:
                    request.target = "CURRENT_ITEM"

                request.resolved_reference = ref_val

                # For RENAME_FILE / MOVE_FILE, ensure required parameter is present, otherwise flag clarification
                if request.intent == AssistantIntent.RENAME_FILE and not request.parameters.get("new_name"):
                    request.requires_clarification = True
                elif request.intent == AssistantIntent.MOVE_FILE and not request.parameters.get("destination"):
                    request.requires_clarification = True
                else:
                    request.requires_clarification = False

            elif file_ctx and self.is_expired(file_ctx, now):
                request.requires_clarification = True
                request.resolved_reference = None
            else:
                # Check memory for last file/item turn
                last_turn = memory.get_last_turn() if memory else None
                if last_turn and last_turn.target and last_turn.target != "UNKNOWN":
                    request.target = request.target or "CURRENT_ITEM"
                    request.resolved_reference = last_turn.target
                    if request.intent == AssistantIntent.RENAME_FILE and not request.parameters.get("new_name"):
                        request.requires_clarification = True
                    elif request.intent == AssistantIntent.MOVE_FILE and not request.parameters.get("destination"):
                        request.requires_clarification = True
                    else:
                        request.requires_clarification = False
                else:
                    request.requires_clarification = True
                    request.resolved_reference = None

            self.update_context(request, now)
            return request

        # 3. DOWNLOAD INTENT
        if request.intent == AssistantIntent.DOWNLOAD:
            item_ctx = self._symbolic_context.get("CURRENT_ITEM")
            if item_ctx and not self.is_expired(item_ctx, now):
                request.target = "CURRENT_ITEM"
                request.resolved_reference = item_ctx["value"]
                request.requires_clarification = False
            elif item_ctx and self.is_expired(item_ctx, now):
                request.requires_clarification = True
                request.resolved_reference = None
            else:
                last_turn = memory.get_last_turn() if memory else None
                if last_turn and last_turn.target and last_turn.target != "UNKNOWN":
                    request.target = "CURRENT_ITEM"
                    request.resolved_reference = last_turn.target
                    request.requires_clarification = False
                else:
                    if ctx_ref in ("it", "that", "there") or request.target == "UNKNOWN":
                        request.requires_clarification = True
                        request.resolved_reference = None

            self.update_context(request, now)
            return request

        # General context fallback check
        if ctx_ref in ("it", "that", "there"):
            last_turn = memory.get_last_turn() if memory else None
            if not self._symbolic_context and (not last_turn or last_turn.target in (None, "UNKNOWN")):
                request.requires_clarification = True
                request.resolved_reference = None

        self.update_context(request, now)
        return request

    def get_symbolic_context(self) -> Dict[str, Dict[str, Any]]:
        """
        Returns a copy of active symbolic context.
        """
        return dict(self._symbolic_context)
