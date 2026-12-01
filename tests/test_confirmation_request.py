"""
Unit tests for ConfirmationRequest and Plan Fingerprinting (Part 18).
"""

import unittest
from assistant.assistant_intent import AssistantIntent
from confirmation.confirmation_request import ConfirmationRequest, calculate_plan_fingerprint
from confirmation.confirmation_state import ConfirmationState
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep


class TestConfirmationRequest(unittest.TestCase):
    """
    Test suite for ConfirmationRequest model and SHA-256 fingerprinting.
    """

    def test_plan_fingerprint_deterministic_stability(self):
        p1 = TaskPlan(plan_id="p1", original_request="download report")
        p1.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="report.pdf"))

        p2 = TaskPlan(plan_id="p1", original_request="download report")
        p2.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="report.pdf"))

        fp1 = calculate_plan_fingerprint(p1)
        fp2 = calculate_plan_fingerprint(p2)

        self.assertEqual(fp1, fp2)
        self.assertEqual(len(fp1), 64)  # SHA-256 hex digest length

    def test_plan_fingerprint_changes_on_modification(self):
        p1 = TaskPlan(plan_id="p1", original_request="download report")
        p1.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="report.pdf"))

        # Modified target
        p2 = TaskPlan(plan_id="p1", original_request="download report")
        p2.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="secret.pdf"))

        fp1 = calculate_plan_fingerprint(p1)
        fp2 = calculate_plan_fingerprint(p2)

        self.assertNotEqual(fp1, fp2)

    def test_confirmation_request_model(self):
        req = ConfirmationRequest(
            confirmation_id="c1",
            plan_id="p1",
            plan_fingerprint="abc123hash",
            user_id="u1",
            created_at=100.0,
            expires_at=130.0,
            summary="Download report"
        )
        self.assertFalse(req.is_expired(120.0))
        self.assertTrue(req.is_expired(131.0))
        self.assertFalse(req.is_consumed)

        data = req.to_dict()
        self.assertEqual(data["confirmation_id"], "c1")
        self.assertEqual(data["plan_fingerprint"], "abc123hash")
        self.assertEqual(data["state"], "PENDING")


if __name__ == "__main__":
    unittest.main()
