"""
WorkflowSerializer Implementation for Part 27 — Intelligent Task Learning & Workflow Memory.
Provides safe, structured JSON serialization and deserialization for WorkflowDefinition objects.
STRICT SAFETY ENFORCEMENT — PURE JSON PARSING ONLY. NO PICKLE, EVAL, OR EXEC.
"""

import json
import logging
from typing import Any, Dict, List, Optional, Tuple
from workflow.workflow_definition import WorkflowDefinition

logger = logging.getLogger("MultimodalControl")


class WorkflowSerializer:
    """
    Safely serializes and deserializes WorkflowDefinition objects to/from JSON strings.
    Fails closed cleanly on corrupted or malformed data.
    """

    @staticmethod
    def serialize(workflow: WorkflowDefinition, indent: Optional[int] = None) -> str:
        """
        Serializes a WorkflowDefinition object to a JSON string.
        """
        if not isinstance(workflow, WorkflowDefinition):
            raise TypeError("Object provided to WorkflowSerializer.serialize must be a WorkflowDefinition instance.")

        data_dict = workflow.to_dict()
        return json.dumps(data_dict, indent=indent, ensure_ascii=False)

    @staticmethod
    def deserialize(json_str: str) -> Tuple[Optional[WorkflowDefinition], Optional[str]]:
        """
        Safely deserializes a JSON string into a WorkflowDefinition object.
        Returns: (workflow_object, error_message)
        """
        if not json_str or not isinstance(json_str, str) or not json_str.strip():
            return None, "MALFORMED_JSON: Empty or non-string input provided."

        try:
            parsed = json.loads(json_str)
            if not isinstance(parsed, dict):
                return None, "MALFORMED_JSON: Expected JSON object dict at root."

            # Verify required fields
            required_keys = {"workflow_id", "name", "normalized_trigger", "ordered_steps", "owner_user_id"}
            missing_keys = required_keys - set(parsed.keys())
            if missing_keys:
                return None, f"SCHEMA_VALIDATION_FAILED: Missing required fields: {missing_keys}"

            wf = WorkflowDefinition.from_dict(parsed)
            return wf, None

        except json.JSONDecodeError as e:
            logger.warning(f"WorkflowSerializer JSONDecodeError: {e}")
            return None, f"MALFORMED_JSON_SYNTAX: {str(e)}"
        except Exception as e:
            logger.warning(f"WorkflowSerializer deserialization error: {e}")
            return None, f"DESERIALIZATION_FAILED: {str(e)}"

    @staticmethod
    def serialize_list(workflows: List[WorkflowDefinition], indent: Optional[int] = None) -> str:
        """
        Serializes a list of WorkflowDefinition objects to a JSON string array.
        """
        if not isinstance(workflows, list):
            raise TypeError("Input to serialize_list must be a list of WorkflowDefinition objects.")

        data_list = [wf.to_dict() for wf in workflows if isinstance(wf, WorkflowDefinition)]
        return json.dumps(data_list, indent=indent, ensure_ascii=False)

    @staticmethod
    def deserialize_list(json_str: str) -> Tuple[List[WorkflowDefinition], Optional[str]]:
        """
        Safely deserializes a JSON string array into a list of WorkflowDefinition objects.
        """
        if not json_str or not isinstance(json_str, str) or not json_str.strip():
            return [], "MALFORMED_JSON: Empty or non-string input provided."

        try:
            parsed = json.loads(json_str)
            if not isinstance(parsed, list):
                return [], "MALFORMED_JSON: Expected JSON array at root."

            results = []
            for idx, item in enumerate(parsed):
                if isinstance(item, dict):
                    wf = WorkflowDefinition.from_dict(item)
                    results.append(wf)
                else:
                    logger.warning(f"Skipping non-dict item at index {idx} during workflow list deserialization.")

            return results, None

        except json.JSONDecodeError as e:
            logger.warning(f"WorkflowSerializer deserialize_list JSONDecodeError: {e}")
            return [], f"MALFORMED_JSON_SYNTAX: {str(e)}"
        except Exception as e:
            logger.warning(f"WorkflowSerializer deserialize_list error: {e}")
            return [], f"DESERIALIZATION_FAILED: {str(e)}"
