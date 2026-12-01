"""
Unit tests for ValidationResult model and ValidationState Enum.
"""

import unittest
from safety.validation_result import ValidationResult, ValidationState


class TestValidationResult(unittest.TestCase):
    """
    Test suite for ValidationResult and ValidationState dataclass representation and dictionary serialization.
    """

    def test_validation_state_enum(self) -> None:
        """Test ValidationState Enum values."""
        self.assertEqual(ValidationState.VALID.value, "VALID")
        self.assertEqual(ValidationState.INVALID_INTENT.value, "INVALID_INTENT")
        self.assertEqual(ValidationState.LOW_CONFIDENCE.value, "LOW_CONFIDENCE")
        self.assertEqual(ValidationState.MISSING_PARAMETER.value, "MISSING_PARAMETER")
        self.assertEqual(ValidationState.CONFLICT.value, "CONFLICT")
        self.assertEqual(ValidationState.SAFETY_OVERRIDE.value, "SAFETY_OVERRIDE")
        self.assertEqual(ValidationState.CONFIRMATION_REQUIRED.value, "CONFIRMATION_REQUIRED")
        self.assertEqual(ValidationState.CONTEXT_EXPIRED.value, "CONTEXT_EXPIRED")
        self.assertEqual(ValidationState.DISABLED.value, "DISABLED")

    def test_validation_result_creation_and_to_dict(self) -> None:
        """Test creating ValidationResult and converting to dictionary."""
        res = ValidationResult(
            is_valid=True,
            is_safe=True,
            requires_confirmation=False,
            intent="LEFT_CLICK",
            query=None,
            confidence=0.95,
            reason="Validated",
            validation_state=ValidationState.VALID,
        )

        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertFalse(res.requires_confirmation)
        self.assertEqual(res.intent, "LEFT_CLICK")
        self.assertEqual(res.confidence, 0.95)

        d = res.to_dict()
        self.assertEqual(d["validation_state"], "VALID")
        self.assertEqual(d["intent"], "LEFT_CLICK")
        self.assertTrue(d["is_valid"])


if __name__ == "__main__":
    unittest.main()
