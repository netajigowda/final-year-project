"""
Unit Tests for TaskPlanner in Part 15 — JARVIS Task Planner.
Comprehensive test suite verifying single-step planning, multi-step dependencies,
parameter validation, risk aggregation, confirmation flagging, context preservation,
multilingual inputs, deterministic repeated planning, and strict safety rules.
PURE TEST SUITE — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
from assistant.assistant_core import AssistantCore
from assistant.assistant_intent import AssistantIntent, RiskLevel
from assistant.assistant_request import AssistantRequest
from planner.task_planner import TaskPlanner
from planner.task_plan import TaskPlan
from planner.planning_result import PlanningResult


class TestTaskPlanner(unittest.TestCase):
    """
    Test suite for TaskPlanner rules and planning pipeline.
    """

    def setUp(self) -> None:
        self.core = AssistantCore()
        self.planner = TaskPlanner()

    def test_6_empty_request(self) -> None:
        """6. Empty request returns failed PlanningResult with message."""
        req = AssistantRequest(intent=AssistantIntent.NONE, original_text="", normalized_text="")
        res = self.planner.create_plan(req)
        self.assertFalse(res.success)
        self.assertIn("didn't receive", res.message)

    def test_7_8_open_application_single_step(self) -> None:
        """7 & 8. 'Open Chrome' -> single-step plan, OPEN_APPLICATION intent, LOW_RISK, READY."""
        req = self.core.parse_request("Open Chrome", timestamp=100.0)
        res = self.planner.create_plan(req, plan_id="plan_1")
        self.assertTrue(res.success)
        self.assertEqual(res.plan.step_count(), 1)

        step = res.plan.get_step(1)
        self.assertEqual(step.intent, "OPEN_APPLICATION")
        self.assertEqual(step.target, "Chrome")
        self.assertEqual(step.risk_level, "LOW_RISK")
        self.assertEqual(step.status, "READY")

    def test_9_search_single_step(self) -> None:
        """9. 'Search for Java tutorials' -> SEARCH intent with query parameter."""
        req = self.core.parse_request("Search for Java tutorials", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertTrue(res.success)
        step = res.plan.get_step(1)
        self.assertEqual(step.intent, "SEARCH")
        self.assertEqual(step.parameters.get("query"), "java tutorials")
        self.assertEqual(step.risk_level, "SAFE")

    def test_10_take_screenshot_single_step(self) -> None:
        """10. 'Take a screenshot' -> TAKE_SCREENSHOT intent, LOW_RISK, READY."""
        req = self.core.parse_request("Take a screenshot", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertTrue(res.success)
        step = res.plan.get_step(1)
        self.assertEqual(step.intent, "TAKE_SCREENSHOT")
        self.assertEqual(step.risk_level, "LOW_RISK")

    def test_11_12_multi_step_request_and_dependencies(self) -> None:
        """11 & 12. 'Open Chrome and search for Java Spring Boot tutorials' -> 2 steps, step 2 depends on step 1."""
        req = self.core.parse_request("Open Chrome and search for Java Spring Boot tutorials", timestamp=100.0)
        res = self.planner.create_plan(req, plan_id="plan_multi")
        self.assertTrue(res.success)
        self.assertEqual(res.plan.step_count(), 2)

        s1 = res.plan.get_step(1)
        s2 = res.plan.get_step(2)

        self.assertEqual(s1.intent, "OPEN_APPLICATION")
        self.assertEqual(s1.target, "Chrome")
        self.assertEqual(s1.dependencies, [])

        self.assertEqual(s2.intent, "SEARCH")
        self.assertEqual(s2.parameters.get("query"), "java spring boot tutorials")
        self.assertEqual(s2.dependencies, ["step_1"])

    def test_13_14_15_download_and_move_file_plan(self) -> None:
        """13, 14, 15. 'Download this file and move it to Documents' -> 2 steps, CONFIRMATION_REQUIRED status."""
        req = self.core.parse_request("Download this file and move it to Documents", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertTrue(res.success)
        self.assertEqual(res.plan.step_count(), 2)
        self.assertTrue(res.plan.requires_confirmation)
        self.assertEqual(res.plan.status, "CONFIRMATION_REQUIRED")

        s1 = res.plan.get_step(1)
        s2 = res.plan.get_step(2)

        self.assertEqual(s1.intent, "DOWNLOAD")
        self.assertEqual(s1.target, "CURRENT_ITEM")

        self.assertEqual(s2.intent, "MOVE_FILE")
        self.assertEqual(s2.target, "CURRENT_ITEM")
        self.assertEqual(s2.parameters.get("destination"), "documents")
        self.assertEqual(s2.dependencies, ["step_1"])

    def test_16_17_18_19_missing_parameters_and_missing_context(self) -> None:
        """16, 17, 18, 19. 'Rename it to final report' with missing context -> requires_clarification = True."""
        req = self.core.parse_request("Rename it to final report", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertFalse(res.success)
        self.assertTrue(res.requires_clarification)
        self.assertIsNone(res.plan)

    def test_20_context_reference_preservation(self) -> None:
        """20. Context references (e.g. CURRENT_ITEM, CURRENT_FILE) preserved as symbolic targets."""
        self.core.parse_request("Open project.pdf", timestamp=100.0)
        req2 = self.core.parse_request("Rename it to final report", timestamp=105.0)
        res = self.planner.create_plan(req2)
        self.assertTrue(res.success)
        step = res.plan.get_step(1)
        self.assertEqual(step.target, "CURRENT_FILE")
        self.assertEqual(step.parameters.get("new_name"), "final report")

    def test_21_context_expiration_fails_planning(self) -> None:
        """21. Context reference expired (>30s) -> requires_clarification = True."""
        self.core.parse_request("Download this file", timestamp=100.0)
        # 40s later
        req2 = self.core.parse_request("Move it to Documents", timestamp=140.0)
        res = self.planner.create_plan(req2)
        self.assertFalse(res.success)
        self.assertTrue(res.requires_clarification)

    def test_22_23_risk_aggregation_and_confirmation_requirement(self) -> None:
        """22 & 23. Plan overall risk aggregates highest step risk (LOW_RISK + CONFIRMATION_REQUIRED -> CONFIRMATION_REQUIRED)."""
        req = self.core.parse_request("Open Chrome and download this file", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertTrue(res.success)
        self.assertEqual(res.plan.overall_risk_level, "CONFIRMATION_REQUIRED")
        self.assertTrue(res.plan.requires_confirmation)
        self.assertEqual(res.plan.status, "CONFIRMATION_REQUIRED")

    def test_24_high_risk_system_command(self) -> None:
        """24. 'Shutdown my laptop' -> HIGH_RISK, requires_confirmation = True, status = CONFIRMATION_REQUIRED."""
        req = self.core.parse_request("Shutdown my laptop", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertTrue(res.success)
        self.assertEqual(res.plan.overall_risk_level, "HIGH_RISK")
        self.assertTrue(res.plan.requires_confirmation)
        self.assertEqual(res.plan.status, "CONFIRMATION_REQUIRED")

    def test_25_unknown_intent(self) -> None:
        """25. Unknown command ('do something amazing with my laptop') -> fails safely with requires_clarification."""
        req = self.core.parse_request("do something amazing with my laptop", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertFalse(res.success)
        self.assertTrue(res.requires_clarification)
        self.assertIsNone(res.plan)

    def test_28_deterministic_repeated_planning(self) -> None:
        """28. Repeated planning of same AssistantRequest produces identical plan contents."""
        req = self.core.parse_request("Open Chrome and search for Java", timestamp=100.0)
        res1 = self.planner.create_plan(req, plan_id="plan_repeat")
        res2 = self.planner.create_plan(req, plan_id="plan_repeat")
        self.assertEqual(res1.plan.to_dict(), res2.plan.to_dict())

    def test_29_multilingual_normalized_request(self) -> None:
        """29. Multilingual normalized request ('దీన్ని డౌన్లోడ్ చేయి' -> DOWNLOAD) creates valid plan."""
        req = self.core.parse_request("download this", language="te", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertTrue(res.success)
        step = res.plan.get_step(1)
        self.assertEqual(step.intent, "DOWNLOAD")
        self.assertEqual(step.target, "CURRENT_ITEM")

    def test_30_no_execution_side_effects(self) -> None:
        """30. Planning creates plans without executing computer actions or modifying external state."""
        req = self.core.parse_request("Open Chrome", timestamp=100.0)
        res = self.planner.create_plan(req)
        self.assertTrue(res.success)
        # Step status remains READY / CONFIRMATION_REQUIRED, never COMPLETED
        self.assertIn(res.plan.status, ("READY", "CONFIRMATION_REQUIRED"))
        self.assertEqual(res.plan.steps[0].status, "READY")

    def test_31_safety_no_forbidden_imports(self) -> None:
        """31. SAFETY TEST — Proves TaskPlanner modules contain no pyautogui, subprocess, os.system, or webbrowser imports."""
        import planner.task_planner as p_mod
        import planner.task_plan as plan_mod
        import planner.task_step as step_mod
        import planner.planning_result as res_mod

        forbidden = ["pyautogui", "subprocess", "os.system", "webbrowser", "eval(", "exec("]
        for mod in (p_mod, plan_mod, step_mod, res_mod):
            src = inspect.getsource(mod)
            for term in forbidden:
                self.assertNotIn(term, src, f"Forbidden term '{term}' found in module {mod.__name__}!")


if __name__ == "__main__":
    unittest.main()
