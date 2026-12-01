"""
ParameterExtractor Engine for Part 13 — Natural Language Intent Understanding.
Extracts structured parameters, symbolic targets, context references, and clarification requirements from text.
PURE TEXT PROCESSING ONLY — NO FILESYSTEM OR OS INTERACTION.
"""

import re
from typing import Any, Dict, NamedTuple, Optional, Tuple
from assistant.assistant_intent import AssistantIntent


class ExtractionResult(NamedTuple):
    target: Optional[str]
    parameters: Dict[str, Any]
    context_reference: Optional[str]
    requires_clarification: bool


class ParameterExtractor:
    """
    Extracts structured parameters, targets, and context references from natural language commands.
    """

    CONTEXT_TARGET_MAP: Dict[str, Tuple[str, str]] = {
        "this file": ("CURRENT_ITEM", "this file"),
        "the selected file": ("CURRENT_ITEM", "the selected file"),
        "the current file": ("CURRENT_ITEM", "the current file"),
        "current file": ("CURRENT_ITEM", "current file"),
        "this pdf": ("CURRENT_ITEM", "this pdf"),
        "this doc": ("CURRENT_ITEM", "this doc"),
        "the current document": ("CURRENT_DOCUMENT", "the current document"),
        "this document": ("CURRENT_DOCUMENT", "this document"),
        "current document": ("CURRENT_DOCUMENT", "current document"),
        "the selected text": ("SELECTED_TEXT", "the selected text"),
        "selected text": ("SELECTED_TEXT", "selected text"),
        "this text": ("SELECTED_TEXT", "this text"),
        "the current page": ("CURRENT_PAGE", "the current page"),
        "this page": ("CURRENT_PAGE", "this page"),
        "here": ("CURRENT_SCREEN", "here"),
        "this": ("CURRENT_ITEM", "this"),
        "it": ("PREVIOUS_RESULT", "it"),
        "that": ("PREVIOUS_RESULT", "that"),
        "there": ("PREVIOUS_RESULT", "there"),
    }

    def __init__(self) -> None:
        """Initialize ParameterExtractor."""
        pass

    def extract_context_target(self, text: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Extracts symbolic target code and context reference string from text.
        Returns (target, context_reference).
        """
        if not text:
            return None, None

        lower_text = text.lower()
        sorted_keys = sorted(self.CONTEXT_TARGET_MAP.keys(), key=len, reverse=True)
        for key in sorted_keys:
            pattern = r"\b" + re.escape(key) + r"\b"
            if re.search(pattern, lower_text):
                target_code, ref_str = self.CONTEXT_TARGET_MAP[key]
                return target_code, ref_str
        return None, None

    def extract(self, text: str, intent: AssistantIntent) -> ExtractionResult:
        """
        Extracts structured parameters, targets, context references, and clarification flag
        based on the recognized intent and text content.

        Args:
            text (str): Normalized or raw text command.
            intent (AssistantIntent): Recognized intent enum.

        Returns:
            ExtractionResult: (target, parameters, context_reference, requires_clarification)
        """
        clean = text.lower().strip() if text else ""
        target, context_ref = self.extract_context_target(clean)
        parameters: Dict[str, Any] = {}
        requires_clarification = False

        # 1. OPEN_APPLICATION
        if intent == AssistantIntent.OPEN_APPLICATION:
            m = re.search(
                r"^(?:open|launch|start|run)\s+(?:application\s+|app\s+)?(.+)$",
                clean,
            )
            if m:
                app_name = m.group(1).strip()
                app_name = re.sub(r"\s+(?:please|for me)$", "", app_name).strip().title()
                parameters["application"] = app_name
                target = app_name
            else:
                requires_clarification = True

        # 2. CLOSE_APPLICATION
        elif intent == AssistantIntent.CLOSE_APPLICATION:
            m = re.search(
                r"^(?:close|quit|exit|terminate)\s+(?:application\s+|app\s+)?(.+)$",
                clean,
            )
            if m:
                app_name = m.group(1).strip().title()
                parameters["application"] = app_name
                target = app_name
            else:
                requires_clarification = True

        # 3. SEARCH
        elif intent == AssistantIntent.SEARCH:
            # Match phrases like "search for java tutorials", "look up java tutorials", "find information about java", "search the web for spring boot"
            m = re.search(
                r"^(?:search the web for|search for|search|look up|find information about|google)\s+(?:for\s+)?(.+)$",
                clean,
            )
            if m:
                query = m.group(1).strip()
                parameters["query"] = query
            else:
                # Fallback search extraction
                words = clean.split()
                if len(words) > 1:
                    parameters["query"] = " ".join(words[1:])
                else:
                    requires_clarification = True

        # 4. CREATE_FOLDER
        elif intent == AssistantIntent.CREATE_FOLDER:
            m = re.search(
                r"^(?:create|make|add)\s+(?:a\s+)?(?:new\s+)?(?:folder|directory)\s+(?:called|named|with name\s+)?(.+)$",
                clean,
            )
            if m:
                folder_name = m.group(1).strip()
                parameters["folder_name"] = folder_name
                parameters["name"] = folder_name
                target = folder_name
            else:
                # Default folder creation without name
                parameters["folder_name"] = "New Folder"
                target = target or "CURRENT_ITEM"

        # 5. CREATE_FILE
        elif intent == AssistantIntent.CREATE_FILE:
            m = re.search(
                r"^(?:create|make|add)\s+(?:a\s+)?(?:new\s+)?file\s+(?:called|named|with name\s+)?(.+)$",
                clean,
            )
            if m:
                file_name = m.group(1).strip()
                parameters["file_name"] = file_name
                parameters["name"] = file_name
                target = file_name
            else:
                requires_clarification = True

        # OPEN_FILE
        elif intent == AssistantIntent.OPEN_FILE:
            m = re.search(r"^(?:open|view)\s+(.+)$", clean)
            if m:
                fname = m.group(1).strip()
                if fname not in ("this file", "the current document", "this document", "the file", "it", "this", "that"):
                    parameters["file_name"] = fname
                    target = fname
            target = target or "CURRENT_FILE"

        # 6. RENAME_FILE
        elif intent == AssistantIntent.RENAME_FILE:
            # Matches: "rename this to project report", "rename this file to project report", "change the file name to project report"
            m = re.search(
                r"^(?:rename|change\s+(?:the\s+)?file\s+name)\s*(?:this\s+file|this|it|the\s+file|that)?\s*(?:to|as)\s+(.+)$",
                clean,
            )
            if m:
                new_name = m.group(1).strip()
                parameters["new_name"] = new_name
                target = target or "CURRENT_ITEM"
            else:
                target = target or "CURRENT_ITEM"
                requires_clarification = True

        # 7. MOVE_FILE
        elif intent == AssistantIntent.MOVE_FILE:
            # Matches: "move this to documents", "move this file to documents", "put this file in documents"
            m = re.search(
                r"^(?:move|put)\s*(?:this\s+file|this|it|that|the\s+file)?\s*(?:to|in|into)\s+(.+)$",
                clean,
            )
            if m:
                destination = m.group(1).strip()
                parameters["destination"] = destination
                target = target or "PREVIOUS_RESULT" if context_ref in ("it", "that") else (target or "CURRENT_ITEM")
            else:
                target = target or "PREVIOUS_RESULT" if context_ref in ("it", "that") else (target or "CURRENT_ITEM")
                requires_clarification = True

        # 8. DOWNLOAD
        elif intent == AssistantIntent.DOWNLOAD:
            # Check if explicit file specified e.g. "download project.pdf"
            m = re.search(r"^download\s+(?!this\b|the\b|it\b|here\b|current\b)(.+)$", clean)
            if m:
                file_name = m.group(1).strip()
                parameters["file_name"] = file_name
                target = file_name
            else:
                target = target or "CURRENT_ITEM"
                parameters["target"] = target
                if context_ref in ("it", "that") and target == "UNKNOWN":
                    requires_clarification = True

            if "pdf" in clean:
                parameters["file_type"] = "PDF"
            elif "image" in clean or "picture" in clean:
                parameters["file_type"] = "IMAGE"

        # 9. FIND_FILE
        elif intent == AssistantIntent.FIND_FILE:
            m = re.search(r"^(?:find|locate|search for file)\s+(?:my\s+|the\s+)?(.+)$", clean)
            if m:
                query = m.group(1).strip()
                # strip trailing 'file' if present e.g. "resume file" -> "resume"
                query_clean = re.sub(r"\s+file$", "", query).strip()
                parameters["query"] = query_clean
                parameters["file_name"] = query_clean
                target = query_clean
            else:
                requires_clarification = True

        # 10. COPY / PASTE
        elif intent in (AssistantIntent.COPY_TEXT, AssistantIntent.COPY_FILE):
            target = target or "CURRENT_ITEM"
            parameters["target"] = target

        elif intent == AssistantIntent.PASTE_TEXT:
            target = target or "PREVIOUS_RESULT"
            parameters["target"] = target

        # Context clarification check: if target is UNKNOWN or 'it'/'that' without target context
        if context_ref in ("it", "that", "there"):
            requires_clarification = True

        return ExtractionResult(
            target=target,
            parameters=parameters,
            context_reference=context_ref,
            requires_clarification=requires_clarification,
        )
