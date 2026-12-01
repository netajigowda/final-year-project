"""
Unit tests for IntentValidator class.
Verifies intent validation rules, confidence checks, search validation,
safety overrides, conflict handling, input robustness, and configuration parameters.
"""

import unittest
from context.context_manager import ContextIntentResult
from safety.intent_validator import IntentValidator
from safety.validation_result import ValidationResult, ValidationState


class TestIntentValidator(unittest.TestCase):
    """
    Test suite for IntentValidator implementation.
    """

    def setUp(self) -> None:
        self.validator = IntentValidator({"enabled": True, "minimum_confidence": 0.70})

    # Basic Validation Tests (1-10)
    def test_1_none_rejected(self) -> None:
        """1. NONE intent rejected."""
        res = self.validator.validate(ContextIntentResult("NONE", confidence=0.9))
        self.assertFalse(res.is_valid)
        self.assertFalse(res.is_safe)
        self.assertEqual(res.validation_state, ValidationState.INVALID_INTENT)

    def test_2_unknown_rejected(self) -> None:
        """2. UNKNOWN intent rejected."""
        res = self.validator.validate(ContextIntentResult("UNKNOWN", confidence=0.9))
        self.assertFalse(res.is_valid)
        self.assertFalse(res.is_safe)
        self.assertEqual(res.validation_state, ValidationState.INVALID_INTENT)

    def test_3_left_click_accepted(self) -> None:
        """3. LEFT_CLICK accepted."""
        res = self.validator.validate(ContextIntentResult("LEFT_CLICK", confidence=0.85))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertEqual(res.validation_state, ValidationState.VALID)

    def test_4_right_click_accepted(self) -> None:
        """4. RIGHT_CLICK accepted."""
        res = self.validator.validate(ContextIntentResult("RIGHT_CLICK", confidence=0.85))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertEqual(res.validation_state, ValidationState.VALID)

    def test_5_double_click_accepted(self) -> None:
        """5. DOUBLE_CLICK accepted."""
        res = self.validator.validate(ContextIntentResult("DOUBLE_CLICK", confidence=0.85))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)

    def test_6_scroll_up_accepted(self) -> None:
        """6. SCROLL_UP accepted."""
        res = self.validator.validate(ContextIntentResult("SCROLL_UP", confidence=0.85))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)

    def test_7_scroll_down_accepted(self) -> None:
        """7. SCROLL_DOWN accepted."""
        res = self.validator.validate(ContextIntentResult("SCROLL_DOWN", confidence=0.85))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)

    def test_8_copy_accepted(self) -> None:
        """8. COPY accepted."""
        res = self.validator.validate(ContextIntentResult("COPY", confidence=0.85))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)

    def test_9_paste_accepted(self) -> None:
        """9. PASTE accepted."""
        res = self.validator.validate(ContextIntentResult("PASTE", confidence=0.85))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)

    def test_10_move_cursor_accepted(self) -> None:
        """10. MOVE_CURSOR accepted."""
        res = self.validator.validate(ContextIntentResult("MOVE_CURSOR", confidence=0.85))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)

    # Search Validation Tests (11-13)
    def test_11_search_with_query_accepted(self) -> None:
        """11. SEARCH with query accepted."""
        res = self.validator.validate(ContextIntentResult("SEARCH", query="Java tutorials", confidence=0.9))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertEqual(res.query, "Java tutorials")
        self.assertEqual(res.validation_state, ValidationState.VALID)

    def test_12_search_without_query_rejected(self) -> None:
        """12. SEARCH without query rejected with MISSING_PARAMETER."""
        res = self.validator.validate(ContextIntentResult("SEARCH", query=None, confidence=0.9))
        self.assertFalse(res.is_valid)
        self.assertFalse(res.is_safe)
        self.assertEqual(res.validation_state, ValidationState.MISSING_PARAMETER)

    def test_13_search_query_preserved_correctly(self) -> None:
        """13. SEARCH query preserved correctly when provided."""
        res = self.validator.validate(
            ContextIntentResult("SEARCH", query="Python 3.14", confidence=0.95, used_context=True)
        )
        self.assertTrue(res.is_valid)
        self.assertEqual(res.query, "Python 3.14")

    # Confidence Tests (14-17)
    def test_14_confidence_at_threshold_accepted(self) -> None:
        """14. Confidence exactly at threshold accepted."""
        res = self.validator.validate(ContextIntentResult("LEFT_CLICK", confidence=0.70))
        self.assertTrue(res.is_valid)

    def test_15_confidence_below_threshold_rejected(self) -> None:
        """15. Confidence below threshold rejected with LOW_CONFIDENCE."""
        res = self.validator.validate(ContextIntentResult("LEFT_CLICK", confidence=0.69))
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.LOW_CONFIDENCE)

    def test_16_very_low_confidence_rejected(self) -> None:
        """16. Very low confidence rejected."""
        res = self.validator.validate(ContextIntentResult("LEFT_CLICK", confidence=0.10))
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.LOW_CONFIDENCE)

    def test_17_invalid_confidence_handled_safely(self) -> None:
        """17. Invalid confidence handled safely without crashing."""
        res = self.validator.validate({"intent": "LEFT_CLICK", "confidence": "invalid_num"})
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.LOW_CONFIDENCE)

    # Safety Tests (18-22)
    def test_18_stop_control_accepted_as_safety_override(self) -> None:
        """18. STOP_CONTROL accepted as safety override."""
        res = self.validator.validate(ContextIntentResult("STOP_CONTROL", confidence=0.5))
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertEqual(res.validation_state, ValidationState.SAFETY_OVERRIDE)

    def test_19_stop_control_does_not_require_confirmation(self) -> None:
        """19. STOP_CONTROL does not require confirmation."""
        res = self.validator.validate(ContextIntentResult("STOP_CONTROL", confidence=1.0))
        self.assertFalse(res.requires_confirmation)

    def test_20_conflict_rejected(self) -> None:
        """20. Unresolved conflict rejected with CONFLICT state."""
        res = self.validator.validate(
            ContextIntentResult("UNKNOWN", confidence=0.0, reason="Multimodal conflict detected")
        )
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.CONFLICT)

    def test_21_unknown_intent_rejected(self) -> None:
        """21. Unknown intent string rejected."""
        res = self.validator.validate(ContextIntentResult("DELETE_FILE", confidence=0.99))
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.INVALID_INTENT)

    def test_22_disabled_safety_mode_fails_safely(self) -> None:
        """22. Disabled safety mode fails safely."""
        disabled_validator = IntentValidator({"enabled": False})
        res = disabled_validator.validate(ContextIntentResult("LEFT_CLICK", confidence=0.95))
        self.assertFalse(res.is_valid)
        self.assertFalse(res.is_safe)
        self.assertEqual(res.validation_state, ValidationState.DISABLED)

    # Input Robustness Tests (23-26)
    def test_23_none_input_handled(self) -> None:
        """23. None input handled safely."""
        res = self.validator.validate(None)
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.INVALID_INTENT)

    def test_24_missing_intent_handled(self) -> None:
        """24. Missing intent handled safely."""
        res = self.validator.validate({"confidence": 0.9})
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.INVALID_INTENT)

    def test_25_invalid_query_type_handled(self) -> None:
        """25. Invalid query type handled safely."""
        res = self.validator.validate({"intent": "SEARCH", "query": 12345, "confidence": 0.9})
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.MISSING_PARAMETER)

    def test_26_malformed_input_does_not_crash(self) -> None:
        """26. Malformed input objects do not crash the validator."""
        res = self.validator.validate("unexpected_string_input")
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.INVALID_INTENT)

    # Configuration Tests (27-29)
    def test_27_minimum_confidence_loaded_from_config(self) -> None:
        """27. Minimum confidence configuration setting respected."""
        strict_validator = IntentValidator({"enabled": True, "minimum_confidence": 0.90})
        res = strict_validator.validate(ContextIntentResult("LEFT_CLICK", confidence=0.85))
        self.assertFalse(res.is_valid)
        self.assertEqual(res.validation_state, ValidationState.LOW_CONFIDENCE)

    def test_28_safety_enabled_configuration_works(self) -> None:
        """28. Safety enabled configuration flag respected."""
        v = IntentValidator({"enabled": True, "minimum_confidence": 0.50})
        res = v.validate(ContextIntentResult("LEFT_CLICK", confidence=0.60))
        self.assertTrue(res.is_valid)

    def test_29_confirmation_configuration_respected(self) -> None:
        """29. Confirmation configuration setting stored and accessible."""
        v = IntentValidator({"require_confirmation_for_sensitive_actions": True})
        self.assertTrue(v.require_confirmation_for_sensitive_actions)


if __name__ == "__main__":
    unittest.main()
