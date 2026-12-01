"""
Unit tests for PlanValidationResult model (Part 16).
"""

import unittest
from safety.plan_validation_result import PlanValidationResult, PlanValidationStatus


class TestPlanValidationResult(unittest.TestCase):
    """
    Test suite for PlanValidationResult dataclass and PlanValidationStatus enum.
    """

    def test_default_initialization(self):
        result = PlanValidationResult()
        self.assertFalse(result.is_valid)
        self.assertFalse(result.is_safe)
        self.assertFalse(result.can_execute)
        self.assertFalse(result.requires_confirmation)
        self.assertEqual(result.status, PlanValidationStatus.INVALID.value)
        self.assertEqual(result.risk_level, "SAFE")
        self.assertEqual(result.message, "")
        self.assertIsNone(result.blocked_reason)
        self.assertEqual(result.invalid_steps, [])
        self.assertEqual(result.warnings, [])
        self.assertEqual(result.metadata, {})

    def test_custom_initialization(self):
        result = PlanValidationResult(
            is_valid=True,
            is_safe=True,
            can_execute=True,
            requires_confirmation=False,
            status=PlanValidationStatus.VALID.value,
            risk_level="LOW_RISK",
            message="Plan is valid.",
            invalid_steps=[],
            warnings=["Minor warning"],
            metadata={"test_key": "test_val"}
        )
        self.assertTrue(result.is_valid)
        self.assertTrue(result.is_safe)
        self.assertTrue(result.can_execute)
        self.assertFalse(result.requires_confirmation)
        self.assertEqual(result.status, "VALID")
        self.assertEqual(result.risk_level, "LOW_RISK")
        self.assertEqual(result.message, "Plan is valid.")
        self.assertEqual(result.warnings, ["Minor warning"])
        self.assertEqual(result.metadata["test_key"], "test_val")

    def test_to_dict_conversion(self):
        result = PlanValidationResult(
            is_valid=True,
            is_safe=True,
            can_execute=False,
            requires_confirmation=True,
            status=PlanValidationStatus.HIGH_RISK.value,
            risk_level="HIGH_RISK",
            message="High risk action",
            blocked_reason=None,
            invalid_steps=[],
            warnings=["High risk"],
            metadata={"planner": "JARVIS"}
        )
        data = result.to_dict()
        self.assertIsInstance(data, dict)
        self.assertTrue(data["is_valid"])
        self.assertTrue(data["is_safe"])
        self.assertFalse(data["can_execute"])
        self.assertTrue(data["requires_confirmation"])
        self.assertEqual(data["status"], "HIGH_RISK")
        self.assertEqual(data["risk_level"], "HIGH_RISK")
        self.assertEqual(data["message"], "High risk action")
        self.assertEqual(data["warnings"], ["High risk"])
        self.assertEqual(data["metadata"]["planner"], "JARVIS")

    def test_enum_string_representation(self):
        self.assertEqual(str(PlanValidationStatus.VALID), "VALID")
        self.assertEqual(str(PlanValidationStatus.HIGH_RISK), "HIGH_RISK")
        self.assertEqual(str(PlanValidationStatus.DEPENDENCY_ERROR), "DEPENDENCY_ERROR")


if __name__ == "__main__":
    unittest.main()
