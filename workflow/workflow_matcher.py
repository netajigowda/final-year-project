"""
WorkflowMatcher Implementation for Part 27 — Intelligent Task Learning & Workflow Memory.
Determines if a natural language request matches a previously stored workflow definition.
DETERMINISTIC SIMILARITY COMPUTATION ONLY — NO EXTERNAL LLM DEPENDENCIES OR DIRECT OS EXECUTION.
"""

import re
import logging
from typing import List, Optional, Set, Tuple
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_policy import WorkflowPolicy, DEFAULT_CONFIDENCE_THRESHOLD

logger = logging.getLogger("MultimodalControl")


STOP_WORDS: Set[str] = {
    "a", "an", "the", "for", "to", "in", "on", "at", "of", "and", "or",
    "is", "it", "do", "does", "did", "again", "please", "can", "you", "me", "my",
    "with", "from", "by", "this", "that", "some"
}


def stem_token(token: str) -> str:
    """Simple deterministic stemmer for English suffixes."""
    token = token.lower()
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("es") and len(token) > 3:
        return token[:-2]
    if token.endswith("s") and not token.endswith("ss") and len(token) > 3:
        return token[:-1]
    if token.endswith("ing") and len(token) > 4:
        return token[:-3]
    if token.endswith("ed") and len(token) > 3:
        return token[:-2]
    return token


class WorkflowMatcher:
    """
    Deterministic workflow matcher using normalized text matching, token overlap, stemming, and keyword similarity.
    """

    def __init__(
        self,
        policy: Optional[WorkflowPolicy] = None,
        confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
    ) -> None:
        self.policy: WorkflowPolicy = policy or WorkflowPolicy(confidence_threshold=confidence_threshold)
        self.confidence_threshold: float = self.policy.confidence_threshold

    def normalize_text(self, text: str) -> str:
        """
        Normalizes natural language text for matching (lowercase, strip punctuation, strip extra whitespace).
        """
        if not text:
            return ""
        lowered = str(text).lower()
        cleaned = re.sub(r"[^\w\s]", " ", lowered)
        tokens = cleaned.split()
        return " ".join(tokens)

    def extract_tokens(self, text: str) -> Set[str]:
        """
        Extracts token set from text with simple suffix stemming.
        """
        norm = self.normalize_text(text)
        if not norm:
            return set()
        return {stem_token(t) for t in norm.split()}

    def compute_similarity(self, query: str, trigger: str) -> float:
        """
        Computes deterministic similarity score (0.0 to 1.0) between request query and trigger.
        """
        norm_query = self.normalize_text(query)
        norm_trigger = self.normalize_text(trigger)

        if not norm_query or not norm_trigger:
            return 0.0

        # Exact normalized match
        if norm_query == norm_trigger:
            return 1.0

        # Substring containments
        if norm_trigger in norm_query or norm_query in norm_trigger:
            sub_ratio = min(len(norm_trigger), len(norm_query)) / float(max(len(norm_trigger), len(norm_query)))
            if sub_ratio >= 0.7:
                return round(0.85 + (sub_ratio * 0.1), 3)

        # Token overlap with stemming
        q_tokens = self.extract_tokens(norm_query)
        t_tokens = self.extract_tokens(norm_trigger)

        if not q_tokens or not t_tokens:
            return 0.0

        # Keyword matching excluding stop words
        q_keywords = {t for t in q_tokens if t not in STOP_WORDS}
        t_keywords = {t for t in t_tokens if t not in STOP_WORDS}

        if t_keywords and q_keywords:
            kw_intersection = q_keywords.intersection(t_keywords)
            kw_overlap_ratio = len(kw_intersection) / float(len(t_keywords))
            kw_jaccard = len(kw_intersection) / float(len(q_keywords.union(t_keywords)))
            kw_score = (kw_jaccard * 0.5) + (kw_overlap_ratio * 0.5)
        else:
            kw_score = 0.0

        # Full token overlap
        intersection = q_tokens.intersection(t_tokens)
        union = q_tokens.union(t_tokens)
        jaccard = len(intersection) / float(len(union))
        overlap_trigger_ratio = len(intersection) / float(len(t_tokens))
        token_score = (jaccard * 0.6) + (overlap_trigger_ratio * 0.4)

        score = max(kw_score, token_score)
        return round(score, 3)

    def find_best_match(
        self,
        request_text: str,
        workflows: List[WorkflowDefinition],
    ) -> Tuple[Optional[WorkflowDefinition], float, str]:
        """
        Searches candidate workflows for the best matching enabled workflow.
        Returns: (matched_workflow, confidence, reason)
        """
        if not request_text or not request_text.strip():
            return None, 0.0, "EMPTY_REQUEST: Request string is empty."

        if not workflows:
            return None, 0.0, "NO_WORKFLOWS_STORED: No candidate workflows provided."

        best_wf: Optional[WorkflowDefinition] = None
        best_score: float = -1.0
        best_reason: str = "No match found."

        norm_query = self.normalize_text(request_text)

        for wf in workflows:
            if not wf.enabled:
                continue

            score = self.compute_similarity(norm_query, wf.normalized_trigger)

            if score > best_score:
                best_score = score
                best_wf = wf
                best_reason = f"Matched workflow '{wf.name}' (id={wf.workflow_id}) with trigger '{wf.normalized_trigger}'."

        if best_wf and best_score >= self.confidence_threshold:
            logger.info(f"WorkflowMatcher MATCH SUCCESS: '{best_wf.name}' (score={best_score:.3f} >= threshold={self.confidence_threshold})")
            return best_wf, best_score, best_reason
        elif best_wf:
            logger.info(f"WorkflowMatcher MATCH REJECTED: Best score {best_score:.3f} < threshold {self.confidence_threshold}")
            return None, max(0.0, best_score), f"CONFIDENCE_BELOW_THRESHOLD: Best score {max(0.0, best_score):.3f} is below configured threshold {self.confidence_threshold}."
        else:
            return None, 0.0, "NO_MATCH_FOUND: Request did not match any stored enabled workflow."
