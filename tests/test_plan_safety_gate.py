"""
Comprehensive unit test suite for PlanSafetyGate (Part 16).
Verifies structural validation, dependency checking, risk aggregation, safety invariants,
and forbidden import safety rules.
"""

import sys
import unittest
from assistant.assistant_intent import AssistantIntent, RiskLevel
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.plan_validation_result import PlanValidationResult, PlanValidationStatus


class TestPlanSafetyGate(unittest.TestCase):
    """
    Test suite for PlanSafetyGate.
    """

    def setUp(self):
        self.gate = PlanSafetyGate()

    # 1. Valid single-step plan
    def test_valid_single_step_plan(self):
        plan = TaskPlan(plan_id="p1", original_request="take screenshot", status="READY")
        plan.add_step(
            TaskStep(
                step_id="step_1",
                order=1,
                intent=AssistantIntent.TAKE_SCREENSHOT.value,
                risk_level=RiskLevel.LOW_RISK.value,
                requires_confirmation=False,
                status="READY",
            )
        )
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertTrue(res.can_execute)
        self.assertFalse(res.requires_confirmation)
        self.assertEqual(res.status, PlanValidationStatus.VALID.value)

    # 2. Valid multi-step plan
    def test_valid_multi_step_plan(self):
        plan = TaskPlan(plan_id="p2", original_request="open chrome and search java", status="READY")
        plan.add_step(
            TaskStep(
                step_id="step_1",
                order=1,
                intent=AssistantIntent.OPEN_APPLICATION.value,
                target="Chrome",
                risk_level=RiskLevel.LOW_RISK.value,
            )
        )
        plan.add_step(
            TaskStep(
                step_id="step_2",
                order=2,
                intent=AssistantIntent.SEARCH.value,
                parameters={"query": "Java tutorials"},
                dependencies=["step_1"],
                risk_level=RiskLevel.SAFE.value,
            )
        )
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertTrue(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.VALID.value)

    # 3. Empty plan
    def test_empty_plan(self):
        plan = TaskPlan(plan_id="p3", original_request="empty", status="READY")
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.is_safe)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.EMPTY_PLAN.value)

    # 4. None plan
    def test_none_plan(self):
        res = self.gate.validate(None)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.is_safe)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.EMPTY_PLAN.value)

    # 5. Cancelled plan
    def test_cancelled_plan(self):
        plan = TaskPlan(plan_id="p5", status="CANCELLED")
        plan.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.is_safe)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.BLOCKED.value)
        self.assertIn("cancelled", res.message.lower())

    # 6. Blocked plan
    def test_blocked_plan(self):
        plan = TaskPlan(plan_id="p6", status="BLOCKED", blocked_reason="Security policy violation")
        plan.add_step(TaskStep(step_id="step_1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.BLOCKED.value)
        self.assertEqual(res.blocked_reason, "Security policy violation")

    # 7. Invalid step ID
    def test_invalid_step_id(self):
        plan = TaskPlan(plan_id="p7", status="READY")
        step = TaskStep(step_id="", order=1, intent=AssistantIntent.SCROLL_DOWN.value)
        plan.steps.append(step)
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.INVALID.value)

    # 8. Duplicate step ID
    def test_duplicate_step_id(self):
        plan = TaskPlan(plan_id="p8", status="READY")
        step1 = TaskStep(step_id="dup_step", order=1, intent=AssistantIntent.SCROLL_DOWN.value)
        step2 = TaskStep(step_id="dup_step", order=2, intent=AssistantIntent.SCROLL_UP.value)
        plan.steps.extend([step1, step2])
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.INVALID.value)
        self.assertIn("dup_step", res.invalid_steps)

    # 9. Invalid step order
    def test_invalid_step_order(self):
        plan = TaskPlan(plan_id="p9", status="READY")
        step = TaskStep(step_id="s1", order=0, intent=AssistantIntent.SCROLL_DOWN.value)
        plan.steps.append(step)
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.INVALID.value)

    # 10. Duplicate order
    def test_duplicate_order(self):
        plan = TaskPlan(plan_id="p10", status="READY")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value)
        s2 = TaskStep(step_id="s2", order=1, intent=AssistantIntent.SCROLL_UP.value)
        plan.steps.extend([s1, s2])
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.INVALID.value)

    # 11. Unknown intent
    def test_unknown_intent(self):
        plan = TaskPlan(plan_id="p11", status="READY")
        step = TaskStep(step_id="s1", order=1, intent="DO_MAGIC")
        plan.steps.append(step)
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.UNKNOWN_INTENT.value)
        self.assertIn("s1", res.invalid_steps)

    # 12. Missing parameter
    def test_missing_parameter(self):
        plan = TaskPlan(plan_id="p12", status="READY")
        step = TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target=None)
        plan.steps.append(step)
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.MISSING_PARAMETER.value)
        self.assertIn("s1", res.invalid_steps)

    # 13. Valid dependency
    def test_valid_dependency(self):
        plan = TaskPlan(plan_id="p13", status="READY")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target="Chrome")
        s2 = TaskStep(step_id="s2", order=2, intent=AssistantIntent.SEARCH.value, parameters={"query": "test"}, dependencies=["s1"])
        plan.steps.extend([s1, s2])
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertTrue(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.VALID.value)

    # 14. Missing dependency
    def test_missing_dependency(self):
        plan = TaskPlan(plan_id="p14", status="READY")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SEARCH.value, parameters={"query": "test"}, dependencies=["step_99"])
        plan.steps.append(s1)
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.DEPENDENCY_ERROR.value)
        self.assertIn("s1", res.invalid_steps)

    # 15. Circular dependency
    def test_circular_dependency(self):
        plan = TaskPlan(plan_id="p15", status="READY")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, dependencies=["s2"])
        s2 = TaskStep(step_id="s2", order=2, intent=AssistantIntent.SCROLL_UP.value, dependencies=["s1"])
        plan.steps.extend([s1, s2])
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.DEPENDENCY_ERROR.value)

    # 16. Dependency order violation
    def test_dependency_order_violation(self):
        plan = TaskPlan(plan_id="p16", status="READY")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, dependencies=["s2"])
        s2 = TaskStep(step_id="s2", order=2, intent=AssistantIntent.SCROLL_UP.value)
        plan.steps.extend([s1, s2])
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.DEPENDENCY_ERROR.value)

    # 17. SAFE risk
    def test_safe_risk(self):
        plan = TaskPlan(plan_id="p17", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, risk_level=RiskLevel.SAFE.value))
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertEqual(res.risk_level, "SAFE")
        self.assertTrue(res.can_execute)

    # 18. LOW_RISK
    def test_low_risk(self):
        plan = TaskPlan(plan_id="p18", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.TAKE_SCREENSHOT.value, risk_level=RiskLevel.LOW_RISK.value))
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertEqual(res.risk_level, "LOW_RISK")
        self.assertTrue(res.can_execute)

    # 19. CONFIRMATION_REQUIRED
    def test_confirmation_required(self):
        plan = TaskPlan(plan_id="p19", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="report.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertTrue(res.requires_confirmation)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.CONFIRMATION_REQUIRED.value)

    # 20. HIGH_RISK
    def test_high_risk(self):
        plan = TaskPlan(plan_id="p20", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, risk_level=RiskLevel.HIGH_RISK.value))
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertTrue(res.requires_confirmation)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.HIGH_RISK.value)

    # 21. Risk aggregation
    def test_risk_aggregation(self):
        plan = TaskPlan(plan_id="p21", status="READY", overall_risk_level="SAFE")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target="Chrome", risk_level=RiskLevel.LOW_RISK.value)
        s2 = TaskStep(step_id="s2", order=2, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, dependencies=["s1"], risk_level=RiskLevel.HIGH_RISK.value)
        plan.steps.extend([s1, s2])
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertEqual(res.risk_level, "HIGH_RISK")
        self.assertFalse(res.can_execute)
        self.assertTrue(res.requires_confirmation)

    # 22. Confirmation requirement
    def test_confirmation_requirement(self):
        plan = TaskPlan(plan_id="p22", status="CONFIRMATION_REQUIRED", requires_confirmation=True)
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.TAKE_SCREENSHOT.value))
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertTrue(res.requires_confirmation)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.CONFIRMATION_REQUIRED.value)

    # 23. STOP_CONTROL
    def test_stop_control(self):
        plan = TaskPlan(plan_id="p23", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.STOP_CONTROL.value))
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertTrue(res.is_safe)
        self.assertFalse(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.SAFETY_OVERRIDE.value)

    # 24. Repeated harmless steps
    def test_repeated_harmless_steps(self):
        plan = TaskPlan(plan_id="p24", status="READY")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value)
        s2 = TaskStep(step_id="s2", order=2, intent=AssistantIntent.SCROLL_DOWN.value, dependencies=["s1"])
        plan.steps.extend([s1, s2])
        res = self.gate.validate(plan)
        self.assertTrue(res.is_valid)
        self.assertTrue(res.can_execute)
        self.assertEqual(res.status, PlanValidationStatus.VALID.value)
        self.assertTrue(any("repeated" in w.lower() for w in res.warnings))

    # 25. Deterministic validation
    def test_deterministic_validation(self):
        plan = TaskPlan(plan_id="p25", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.TAKE_SCREENSHOT.value))
        res1 = self.gate.validate(plan)
        res2 = self.gate.validate(plan)
        self.assertEqual(res1.to_dict(), res2.to_dict())

    # 26. No execution side effects
    def test_no_execution_side_effects(self):
        plan = TaskPlan(plan_id="p26", status="READY")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.TAKE_SCREENSHOT.value))
        step_status_before = plan.steps[0].status
        res = self.gate.validate(plan)
        self.assertEqual(plan.steps[0].status, step_status_before)

    # 27. Forbidden import safety test
    def test_forbidden_import_safety(self):
        import ast
        import inspect
        import safety.plan_safety_gate
        import safety.plan_validation_result

        forbidden_targets = {"pyautogui", "subprocess", "webbrowser"}
        for mod in (safety.plan_safety_gate, safety.plan_validation_result):
            source = inspect.getsource(mod)
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        base = alias.name.split('.')[0]
                        self.assertNotIn(base, forbidden_targets, f"Forbidden module '{base}' imported in {mod.__name__}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        base = node.module.split('.')[0]
                        self.assertNotIn(base, forbidden_targets, f"Forbidden module '{base}' imported in {mod.__name__}")

    # 28. can_execute logic
    def test_can_execute_logic(self):
        # Valid plan -> can_execute True
        p_valid = TaskPlan(plan_id="pv", status="READY")
        p_valid.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        self.assertTrue(self.gate.validate(p_valid).can_execute)

        # High risk plan -> can_execute False
        p_hr = TaskPlan(plan_id="phr", status="READY")
        p_hr.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value))
        self.assertFalse(self.gate.validate(p_hr).can_execute)

    # 29. Warnings
    def test_warnings(self):
        plan = TaskPlan(plan_id="p29", status="READY", overall_risk_level="SAFE")
        plan.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, risk_level=RiskLevel.HIGH_RISK.value))
        res = self.gate.validate(plan)
        self.assertTrue(len(res.warnings) > 0)
        self.assertTrue(any("upgraded" in w.lower() for w in res.warnings))

    # 30. Multiple invalid steps
    def test_multiple_invalid_steps(self):
        plan = TaskPlan(plan_id="p30", status="READY")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target=None) # missing param
        plan.steps.append(s1)
        res = self.gate.validate(plan)
        self.assertFalse(res.is_valid)
        self.assertEqual(res.status, PlanValidationStatus.MISSING_PARAMETER.value)
        self.assertIn("s1", res.invalid_steps)

    # ==================== SAFETY INVARIANTS ====================

    def test_invariant_1_invalid_plan(self):
        p = TaskPlan(plan_id="inv1", status="READY")
        p.add_step(TaskStep(step_id="s1", order=1, intent="DO_MAGIC"))
        self.assertFalse(self.gate.validate(p).can_execute)

    def test_invariant_2_confirmation_required_plan(self):
        p = TaskPlan(plan_id="inv2", status="READY")
        p.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="a.txt"))
        self.assertFalse(self.gate.validate(p).can_execute)

    def test_invariant_3_high_risk_plan(self):
        p = TaskPlan(plan_id="inv3", status="READY")
        p.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value))
        self.assertFalse(self.gate.validate(p).can_execute)

    def test_invariant_4_unknown_intent(self):
        p = TaskPlan(plan_id="inv4", status="READY")
        p.add_step(TaskStep(step_id="s1", order=1, intent="UNKNOWN_INTENT_XYZ"))
        self.assertFalse(self.gate.validate(p).can_execute)

    def test_invariant_5_missing_parameter(self):
        p = TaskPlan(plan_id="inv5", status="READY")
        p.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target=""))
        self.assertFalse(self.gate.validate(p).can_execute)

    def test_invariant_6_invalid_dependency(self):
        p = TaskPlan(plan_id="inv6", status="READY")
        p.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, dependencies=["s99"]))
        self.assertFalse(self.gate.validate(p).can_execute)

    def test_invariant_7_circular_dependency(self):
        p = TaskPlan(plan_id="inv7", status="READY")
        s1 = TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value, dependencies=["s2"])
        s2 = TaskStep(step_id="s2", order=2, intent=AssistantIntent.SCROLL_UP.value, dependencies=["s1"])
        p.steps.extend([s1, s2])
        self.assertFalse(self.gate.validate(p).can_execute)

    def test_invariant_8_cancelled_plan(self):
        p = TaskPlan(plan_id="inv8", status="CANCELLED")
        p.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SCROLL_DOWN.value))
        self.assertFalse(self.gate.validate(p).can_execute)

    def test_invariant_9_no_os_apis_imported(self):
        import safety.plan_safety_gate
        import safety.plan_validation_result
        for mod in (safety.plan_safety_gate, safety.plan_validation_result):
            for name in dir(mod):
                self.assertNotIn(name, ['pyautogui', 'subprocess', 'webbrowser'])

    def test_invariant_10_gate_never_executes(self):
        # Verify PlanSafetyGate has only validation methods and no execute methods
        methods = [m for m in dir(self.gate) if not m.startswith('_')]
        for m in methods:
            self.assertNotIn('execute', m.lower())



if __name__ == "__main__":
    unittest.main()
