"""
NaturalLanguageParser Master Engine for Part 13 — Natural Language Intent Understanding.
Unified orchestration layer integrating IntentMatcher, ParameterExtractor, and RiskClassifier.
Handles multi-step command detection, context references, clarification requests, and structured response creation.
PURE SEMANTIC PROCESSING ONLY — NO OS EXECUTIONS, SUBPROCESS, OR PYAUTOGUI IMPORTS.
"""

from typing import Any, Dict, List, Optional, Tuple
from assistant.assistant_intent import AssistantIntent, RiskLevel
from assistant.assistant_request import AssistantRequest
from assistant.assistant_response import AssistantResponse
from assistant.intent_matcher import IntentMatcher, IntentMatchResult
from assistant.parameter_extractor import ParameterExtractor, ExtractionResult
from assistant.risk_classifier import RiskClassifier
from utils.logger import logger


class NaturalLanguageParser:
    """
    Unified Natural Language Understanding Parser for JARVIS Assistant.
    Translates raw natural language commands into structured AssistantRequest and AssistantResponse objects.
    """

    def __init__(self, default_language: str = "en", confidence_threshold: float = 0.70) -> None:
        """
        Initialize NaturalLanguageParser with matcher, extractor, and classifier.
        """
        self.default_language = default_language
        self.confidence_threshold = confidence_threshold
        self.matcher = IntentMatcher()
        self.extractor = ParameterExtractor()
        self.classifier = RiskClassifier()
        logger.info(
            f"NaturalLanguageParser initialized | default_language='{self.default_language}', "
            f"confidence_threshold={self.confidence_threshold}"
        )

    def detect_multi_step(self, raw_text: str, language: str) -> Tuple[bool, List[Dict[str, Any]]]:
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
                        sub_req = self.parse_single_clause(part_text, language)
                        if sub_req.intent != AssistantIntent.UNKNOWN:
                            valid_steps += 1
                        steps.append(
                            {
                                "step": idx,
                                "intent": str(sub_req.intent),
                                "target": sub_req.target,
                                "parameters": sub_req.parameters,
                                "clause_text": part_text,
                                "risk_level": str(sub_req.risk_level),
                            }
                        )

                    if valid_steps >= 2:
                        return True, steps

        return False, []

    def parse_single_clause(self, raw_text: str, language: str = "en") -> AssistantRequest:
        """
        Parses a single natural-language clause into a structured AssistantRequest.
        """
        if not raw_text or not raw_text.strip():
            return AssistantRequest(
                intent=AssistantIntent.NONE,
                original_text=raw_text or "",
                normalized_text="",
                language=language,
                confidence=0.0,
                is_safe=False,
            )

        match_res: IntentMatchResult = self.matcher.match(raw_text)

        if match_res.intent == AssistantIntent.NONE or match_res.clean_text == "":
            return AssistantRequest(
                intent=AssistantIntent.NONE,
                original_text=raw_text,
                normalized_text=match_res.clean_text,
                language=language,
                confidence=match_res.confidence,
                is_safe=False,
            )

        # Confidence check
        if match_res.confidence < self.confidence_threshold or match_res.intent == AssistantIntent.UNKNOWN:
            return AssistantRequest(
                intent=AssistantIntent.UNKNOWN,
                original_text=raw_text,
                normalized_text=match_res.clean_text,
                language=language,
                confidence=0.0,
                target="UNKNOWN",
                parameters={},
                risk_level=RiskLevel.SAFE,
                is_safe=False,
                requires_clarification=False,
            )

        ext_res: ExtractionResult = self.extractor.extract(match_res.clean_text, match_res.intent)
        risk_level: RiskLevel = self.classifier.classify(match_res.intent, ext_res.parameters)
        req_confirmation: bool = self.classifier.requires_confirmation(risk_level)
        is_safe: bool = self.classifier.is_safe(risk_level, match_res.intent)

        return AssistantRequest(
            intent=match_res.intent,
            original_text=raw_text,
            normalized_text=match_res.clean_text,
            language=language,
            confidence=match_res.confidence,
            target=ext_res.target,
            parameters=ext_res.parameters,
            requires_confirmation=req_confirmation,
            risk_level=risk_level,
            is_safe=is_safe,
            context_reference=ext_res.context_reference,
            requires_clarification=ext_res.requires_clarification,
        )

    def parse(self, raw_text: str, language: str = "en") -> AssistantRequest:
        """
        Main entry point for parsing natural language requests. Handles multi-step and single-step commands.

        Args:
            raw_text (str): Input natural language command.
            language (str): Language code.

        Returns:
            AssistantRequest: Structured AssistantRequest model.
        """
        if not raw_text or not raw_text.strip():
            return AssistantRequest(
                intent=AssistantIntent.NONE,
                original_text=raw_text or "",
                normalized_text="",
                language=language,
                confidence=0.0,
                is_safe=False,
            )

        # Check multi-step
        is_multi, steps = self.detect_multi_step(raw_text, language)
        if is_multi and steps:
            primary_intent_str = steps[0].get("intent", "UNKNOWN")
            try:
                primary_intent = AssistantIntent[primary_intent_str]
            except KeyError:
                primary_intent = AssistantIntent.UNKNOWN

            match_res = self.matcher.match(raw_text)
            ext_res = self.extractor.extract(match_res.clean_text, primary_intent)

            return AssistantRequest(
                intent=primary_intent,
                original_text=raw_text,
                normalized_text=match_res.clean_text,
                language=language,
                confidence=0.90,
                target=ext_res.target,
                parameters={"multi_step": True, "steps_count": len(steps)},
                context_reference=ext_res.context_reference,
                is_multi_step=True,
                steps_preview=steps,
                requires_clarification=False,
            )

        return self.parse_single_clause(raw_text, language)

    def create_response(self, request: AssistantRequest) -> AssistantResponse:
        """
        Generates structured AssistantResponse feedback explaining the outcome of semantic resolution.
        """
        if request.intent == AssistantIntent.NONE:
            return AssistantResponse(
                success=True,
                message="Wake word or empty phrase recognized.",
                intent=AssistantIntent.NONE,
                action_required=False,
            )

        if request.intent == AssistantIntent.UNKNOWN or request.confidence < self.confidence_threshold:
            return AssistantResponse(
                success=False,
                message="Could not determine the requested computer action.",
                intent=AssistantIntent.UNKNOWN,
                action_required=False,
                error="UNRECOGNIZED_INTENT",
            )

        if request.requires_clarification:
            return AssistantResponse(
                success=False,
                message="I need more information to understand that command.",
                intent=request.intent,
                action_required=True,
                requires_confirmation=False,
                metadata={"requires_clarification": True},
            )

        # Build natural summary message
        intent_name = str(request.intent).replace("_", " ").lower()
        if request.is_multi_step:
            summary_msg = f"Understood: multi-step command with {len(request.steps_preview)} actions."
        elif request.target and request.target != "CURRENT_ITEM":
            summary_msg = f"Understood: {intent_name} for {request.target}."
        elif request.target == "CURRENT_ITEM":
            summary_msg = f"Understood: {intent_name} the current item."
        else:
            summary_msg = f"Understood: {intent_name}."

        return AssistantResponse(
            success=True,
            message=summary_msg,
            intent=request.intent,
            action_required=not request.requires_confirmation,
            requires_confirmation=request.requires_confirmation,
        )
