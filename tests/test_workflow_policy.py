"""
Unit Tests for WorkflowPolicy in Part 27 — Intelligent Task Learning & Workflow Memory.
"""

import unittest
from authentication.user_role import UserRole
from workflow.workflow_definition import WorkflowDefinition
from workflow.workflow_policy import WorkflowPolicy
from workflow.workflow_step import WorkflowStep


class TestWorkflowPolicy(unittest.TestCase):
    """
    Test suite for WorkflowPolicy security rules, step limits, parameter sanitization, and recursion checks.
    """

    def setUp(self):
        self.policy = WorkflowPolicy(max_steps=5, confidence_threshold=0.75)

    def test_01_role_access_rules(self):
        ok, _ = self.policy.is_role_allowed(UserRole.OWNER)
        self.assertTrue(ok)

        ok, _ = self.policy.is_role_allowed(UserRole.AUTHORIZED_USER)
        self.assertTrue(ok)

        ok, _ = self.policy.is_role_allowed(UserRole.GUEST)
        self.assertFalse(ok)

        ok, _ = self.policy.is_role_allowed(UserRole.UNKNOWN)
        self.assertFalse(ok)

    def test_02_parameter_sanitization(self):
        raw_params = {
            "path": "doc.txt",
            "password": "secret_pass_123",
            "api_key": "abc-xyz-token",
            "metadata": {"token": "sub_token_val"},
        }

        sanitized, was_sanitized = self.policy.sanitize_parameters(raw_params)
        self.assertTrue(was_sanitized)
        self.assertEqual(sanitized["path"], "doc.txt")
        self.assertEqual(sanitized["password"], "[REDACTED]")
        self.assertEqual(sanitized["api_key"], "[REDACTED]")
        self.assertEqual(sanitized["metadata"]["token"], "[REDACTED]")

    def test_03_max_step_limit_and_prohibited_intents(self):
        valid_steps = [WorkflowStep(step_id=f"s{i}", order=i, intent="OPEN_APPLICATION") for i in range(1, 4)]
        ok, _ = self.policy.validate_steps(valid_steps)
        self.assertTrue(ok)

        # Max steps exceeded
        excess_steps = [WorkflowStep(step_id=f"s{i}", order=i, intent="OPEN_APPLICATION") for i in range(1, 7)]
        ok, msg = self.policy.validate_steps(excess_steps)
        self.assertFalse(ok)
        self.assertIn("MAX_STEPS_EXCEEDED", msg)

        # Prohibited intent
        prohibited_steps = [WorkflowStep(step_id="s1", order=1, intent="SYSTEM_SHUTDOWN")]
        ok, msg = self.policy.validate_steps(prohibited_steps)
        self.assertFalse(ok)
        self.assertIn("PROHIBITED_INTENT", msg)

    def test_04_recursion_and_circular_prevention(self):
        step = WorkflowStep(step_id="s1", order=1, intent="OPEN_APPLICATION")
        existing_wf = WorkflowDefinition(
            workflow_id="wf_1",
            name="Run Build",
            description="Run build script",
            normalized_trigger="run build",
            ordered_steps=[step],
            owner_user_id="user_owner",
        )

        # Identical trigger attempt
        ok, msg = self.policy.check_recursion("run build", [existing_wf])
        self.assertFalse(ok)
        self.assertIn("CIRCULAR_TRIGGER", msg)

        # Unique trigger attempt
        ok, msg = self.policy.check_recursion("create new project", [existing_wf])
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
