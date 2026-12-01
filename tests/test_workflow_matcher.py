"""
Unit Tests for WorkflowMatcher in Part 27 — Intelligent Task Learning & Workflow Memory.
"""

import unittest
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_matcher import WorkflowMatcher
from workflow.workflow_step import WorkflowStep


class TestWorkflowMatcher(unittest.TestCase):
    """
    Test suite for WorkflowMatcher similarity computation and matching thresholds.
    """

    def setUp(self):
        self.matcher = WorkflowMatcher(confidence_threshold=0.75)
        self.step = WorkflowStep(step_id="s1", order=1, intent="OPEN_URL")
        self.wf1 = WorkflowDefinition(
            workflow_id="wf_1",
            name="Java Tutorial Search",
            description="Search for java tutorials",
            normalized_trigger="search for java tutorials",
            ordered_steps=[self.step],
            owner_user_id="user_owner",
        )
        self.wf2 = WorkflowDefinition(
            workflow_id="wf_2",
            name="Create Project Folder",
            description="Create project directory and README",
            normalized_trigger="create project folder",
            ordered_steps=[self.step],
            owner_user_id="user_owner",
        )

    def test_01_exact_match(self):
        wf, confidence, reason = self.matcher.find_best_match("search for java tutorials", [self.wf1, self.wf2])
        self.assertIsNotNone(wf)
        self.assertEqual(wf.workflow_id, "wf_1")
        self.assertEqual(confidence, 1.0)

    def test_02_similar_request_match(self):
        wf, confidence, reason = self.matcher.find_best_match("do java tutorial search again", [self.wf1, self.wf2])
        self.assertIsNotNone(wf)
        self.assertEqual(wf.workflow_id, "wf_1")
        self.assertGreaterEqual(confidence, 0.75)

    def test_03_low_confidence_no_match(self):
        wf, confidence, reason = self.matcher.find_best_match("play some rock music", [self.wf1, self.wf2])
        self.assertIsNone(wf)
        self.assertLess(confidence, 0.75)
        self.assertIn("CONFIDENCE_BELOW_THRESHOLD", reason)

    def test_04_disabled_workflow_ignored(self):
        self.wf1.enabled = False
        wf, confidence, reason = self.matcher.find_best_match("search for java tutorials", [self.wf1, self.wf2])
        self.assertIsNone(wf)


if __name__ == "__main__":
    unittest.main()
