"""
PlanSafetyGate implementation for Part 16 — JARVIS Plan Validation + Safety Gate.
Determines plan structural validity, step integrity, dependency correctness, safety risk,
and execution readiness for TaskPlans.
PURE VALIDATION LOGIC ONLY — NO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from typing import Any, Dict, List, Optional, Set, Tuple
from assistant.assistant_intent import AssistantIntent, RiskLevel
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_validation_result import PlanValidationResult, PlanValidationStatus


class PlanSafetyGate:
    """
    Deterministic, side-effect free safety gate that evaluates TaskPlan instances.
    """

    RISK_WEIGHTS: Dict[str, int] = {
        "SAFE": 1,
        "LOW_RISK": 2,
        "CONFIRMATION_REQUIRED": 3,
        "HIGH_RISK": 4,
    }

    WEIGHT_TO_RISK: Dict[int, str] = {
        1: "SAFE",
        2: "LOW_RISK",
        3: "CONFIRMATION_REQUIRED",
        4: "HIGH_RISK",
    }

    ALLOWED_INTENTS: Set[str] = {
        e.value for e in AssistantIntent if e != AssistantIntent.UNKNOWN
    }

    HIGH_RISK_INTENTS: Set[str] = {
        "SYSTEM_SHUTDOWN", "SYSTEM_RESTART", "SYSTEM_SLEEP", "SYSTEM_LOCK"
    }

    CONFIRMATION_INTENTS: Set[str] = {
        "DOWNLOAD", "UPLOAD", "MOVE_FILE", "RENAME_FILE", "CREATE_FILE",
        "CREATE_FOLDER", "CLOSE_APPLICATION", "CLOSE_BROWSER", "DELETE_FILE", "STOP_CONTROL"
    }

    def __init__(self, audit_logger: Optional[Any] = None):
        self.audit_logger = audit_logger

    def validate(self, plan: Optional[TaskPlan]) -> PlanValidationResult:
        """
        Validates a TaskPlan and returns a PlanValidationResult.
        This method is deterministic and side-effect free.
        """
        res = self._eval_validate(plan)
        if self.audit_logger:
            try:
                self.audit_logger.log_safety(
                    passed=res.is_valid and res.is_safe,
                    plan_id=plan.plan_id if plan else "NONE",
                    risk_level=res.risk_level,
                    message=res.message,
                )
            except Exception:
                pass
        return res

    def _eval_validate(self, plan: Optional[TaskPlan]) -> PlanValidationResult:
        warnings: List[str] = []

        # STAGE 1 — EMPTY PLAN
        if plan is None:
            return PlanValidationResult(
                is_valid=False,
                is_safe=False,
                can_execute=False,
                requires_confirmation=False,
                status=PlanValidationStatus.EMPTY_PLAN.value,
                risk_level="SAFE",
                message="Plan is None.",
                blocked_reason="Plan is None.",
                invalid_steps=[],
                warnings=[]
            )

        if plan.step_count() == 0 or len(plan.steps) == 0:
            return PlanValidationResult(
                is_valid=False,
                is_safe=False,
                can_execute=False,
                requires_confirmation=False,
                status=PlanValidationStatus.EMPTY_PLAN.value,
                risk_level="SAFE",
                message="Plan contains zero steps.",
                blocked_reason="Plan contains zero steps.",
                invalid_steps=[],
                warnings=[]
            )

        # STAGE 2 — PLAN STATUS
        plan_status_str = str(plan.status).upper()
        if plan_status_str in ("BLOCKED", "CANCELLED"):
            blocked_msg = plan.blocked_reason or f"Plan status is {plan_status_str}."
            if plan_status_str == "CANCELLED":
                blocked_msg = "Plan has been cancelled."
            return PlanValidationResult(
                is_valid=False,
                is_safe=False,
                can_execute=False,
                requires_confirmation=False,
                status=PlanValidationStatus.BLOCKED.value,
                risk_level="SAFE",
                message=blocked_msg,
                blocked_reason=blocked_msg,
                invalid_steps=[],
                warnings=[]
            )

        # STAGE 3 — STEP COUNT
        if plan.step_count() != len(plan.steps):
            return PlanValidationResult(
                is_valid=False,
                is_safe=False,
                can_execute=False,
                requires_confirmation=False,
                status=PlanValidationStatus.INVALID.value,
                risk_level="SAFE",
                message="Plan step count is inconsistent with steps array length.",
                blocked_reason="Inconsistent step count.",
                invalid_steps=[],
                warnings=[]
            )

        # STAGE 4 — STEP IDs
        step_ids: Set[str] = set()
        step_map: Dict[str, TaskStep] = {}
        for step in plan.steps:
            if not step.step_id or not str(step.step_id).strip():
                return PlanValidationResult(
                    is_valid=False,
                    is_safe=False,
                    can_execute=False,
                    requires_confirmation=False,
                    status=PlanValidationStatus.INVALID.value,
                    risk_level="SAFE",
                    message="Plan contains step with missing or empty step_id.",
                    blocked_reason="Missing or empty step_id.",
                    invalid_steps=[],
                    warnings=[]
                )
            if step.step_id in step_ids:
                return PlanValidationResult(
                    is_valid=False,
                    is_safe=False,
                    can_execute=False,
                    requires_confirmation=False,
                    status=PlanValidationStatus.INVALID.value,
                    risk_level="SAFE",
                    message=f"Duplicate step ID found: '{step.step_id}'.",
                    blocked_reason=f"Duplicate step ID '{step.step_id}'.",
                    invalid_steps=[step.step_id],
                    warnings=[]
                )
            step_ids.add(step.step_id)
            step_map[step.step_id] = step

        # STAGE 5 — STEP ORDER
        orders: Set[int] = set()
        for step in plan.steps:
            if step.order is None or not isinstance(step.order, int) or step.order <= 0:
                return PlanValidationResult(
                    is_valid=False,
                    is_safe=False,
                    can_execute=False,
                    requires_confirmation=False,
                    status=PlanValidationStatus.INVALID.value,
                    risk_level="SAFE",
                    message=f"Step '{step.step_id}' has invalid order value '{step.order}'.",
                    blocked_reason="Invalid step ordering.",
                    invalid_steps=[step.step_id],
                    warnings=[]
                )
            if step.order in orders:
                return PlanValidationResult(
                    is_valid=False,
                    is_safe=False,
                    can_execute=False,
                    requires_confirmation=False,
                    status=PlanValidationStatus.INVALID.value,
                    risk_level="SAFE",
                    message=f"Duplicate step order '{step.order}' found.",
                    blocked_reason="Duplicate step ordering.",
                    invalid_steps=[step.step_id],
                    warnings=[]
                )
            orders.add(step.order)

        # STAGE 6 — INTENT ALLOWLIST
        for step in plan.steps:
            intent_val = step.intent.value if isinstance(step.intent, AssistantIntent) else str(step.intent)
            if intent_val not in self.ALLOWED_INTENTS:
                return PlanValidationResult(
                    is_valid=False,
                    is_safe=False,
                    can_execute=False,
                    requires_confirmation=False,
                    status=PlanValidationStatus.UNKNOWN_INTENT.value,
                    risk_level="SAFE",
                    message=f"Step '{step.step_id}' contains unknown intent '{step.intent}'.",
                    blocked_reason=f"Unknown intent '{step.intent}'.",
                    invalid_steps=[step.step_id],
                    warnings=[]
                )

        # STAGE 7 — REQUIRED PARAMETERS
        for step in plan.steps:
            param_valid, param_msg = self._validate_step_parameters(step)
            if not param_valid:
                return PlanValidationResult(
                    is_valid=False,
                    is_safe=False,
                    can_execute=False,
                    requires_confirmation=False,
                    status=PlanValidationStatus.MISSING_PARAMETER.value,
                    risk_level="SAFE",
                    message=f"Step '{step.step_id}' missing required parameter: {param_msg}.",
                    blocked_reason=f"Missing parameter for step '{step.step_id}'.",
                    invalid_steps=[step.step_id],
                    warnings=[]
                )

        # STAGE 8 — DEPENDENCY GRAPH
        # 8a: Existence of dependencies
        for step in plan.steps:
            for dep in step.dependencies:
                if dep not in step_map:
                    return PlanValidationResult(
                        is_valid=False,
                        is_safe=False,
                        can_execute=False,
                        requires_confirmation=False,
                        status=PlanValidationStatus.DEPENDENCY_ERROR.value,
                        risk_level="SAFE",
                        message=f"Step '{step.step_id}' depends on non-existent step '{dep}'.",
                        blocked_reason=f"Dependency '{dep}' does not exist.",
                        invalid_steps=[step.step_id],
                        warnings=[]
                    )

        # 8b: Dependency order validation (must depend on an earlier step order)
        for step in plan.steps:
            for dep in step.dependencies:
                dep_step = step_map[dep]
                if dep_step.order >= step.order:
                    return PlanValidationResult(
                        is_valid=False,
                        is_safe=False,
                        can_execute=False,
                        requires_confirmation=False,
                        status=PlanValidationStatus.DEPENDENCY_ERROR.value,
                        risk_level="SAFE",
                        message=f"Step '{step.step_id}' (order {step.order}) depends on step '{dep}' with equal or later order ({dep_step.order}).",
                        blocked_reason=f"Dependency order violation in step '{step.step_id}'.",
                        invalid_steps=[step.step_id],
                        warnings=[]
                    )

        # 8c: Circular dependency protection
        cyclic_steps = self._detect_circular_dependencies(plan.steps, step_map)
        if cyclic_steps:
            return PlanValidationResult(
                is_valid=False,
                is_safe=False,
                can_execute=False,
                requires_confirmation=False,
                status=PlanValidationStatus.DEPENDENCY_ERROR.value,
                risk_level="SAFE",
                message=f"Circular dependency detected involving steps: {sorted(list(cyclic_steps))}.",
                blocked_reason="Circular dependency detected.",
                invalid_steps=sorted(list(cyclic_steps)),
                warnings=[]
            )

        # STAGE 9 — DUPLICATE STEPS (Harmless repeat actions allowed)
        seen_intents = [
            step.intent.value if isinstance(step.intent, AssistantIntent) else str(step.intent)
            for step in plan.steps
        ]
        if len(seen_intents) != len(set(seen_intents)):
            warnings.append("Plan contains repeated step actions.")

        # STAGE 10 — RISK VALIDATION & AGGREGATION
        max_risk_weight = 1
        for step in plan.steps:
            risk_str = step.risk_level.value if isinstance(step.risk_level, RiskLevel) else str(step.risk_level)
            weight = self.RISK_WEIGHTS.get(risk_str)
            if weight is None:
                return PlanValidationResult(
                    is_valid=False,
                    is_safe=False,
                    can_execute=False,
                    requires_confirmation=False,
                    status=PlanValidationStatus.BLOCKED.value,
                    risk_level="SAFE",
                    message=f"Step '{step.step_id}' has unrecognized risk level '{step.risk_level}'.",
                    blocked_reason=f"Unrecognized risk level '{step.risk_level}'.",
                    invalid_steps=[step.step_id],
                    warnings=warnings
                )
            if weight > max_risk_weight:
                max_risk_weight = weight

        effective_risk_level = self.WEIGHT_TO_RISK[max_risk_weight]

        claimed_risk_weight = self.RISK_WEIGHTS.get(str(plan.overall_risk_level), 1)
        if claimed_risk_weight < max_risk_weight:
            warnings.append(
                f"Plan claimed risk level '{plan.overall_risk_level}' upgraded to '{effective_risk_level}' based on step analysis."
            )

        # Check special intent conditions
        has_stop_control = any(
            (step.intent.value if isinstance(step.intent, AssistantIntent) else str(step.intent)) == "STOP_CONTROL"
            for step in plan.steps
        )
        has_high_risk = (
            max_risk_weight == 4 or
            any(
                (step.intent.value if isinstance(step.intent, AssistantIntent) else str(step.intent)) in self.HIGH_RISK_INTENTS
                for step in plan.steps
            )
        )
        has_confirmation_req = (
            max_risk_weight >= 3 or
            plan.requires_confirmation or
            plan_status_str == "CONFIRMATION_REQUIRED" or
            any(
                step.requires_confirmation or
                (step.intent.value if isinstance(step.intent, AssistantIntent) else str(step.intent)) in self.CONFIRMATION_INTENTS
                for step in plan.steps
            )
        )

        # STAGE 13 — SAFETY OVERRIDE
        if has_stop_control:
            return PlanValidationResult(
                is_valid=True,
                is_safe=True,
                can_execute=False,
                requires_confirmation=True,
                status=PlanValidationStatus.SAFETY_OVERRIDE.value,
                risk_level=effective_risk_level,
                message="Plan contains STOP_CONTROL safety override command.",
                blocked_reason=None,
                invalid_steps=[],
                warnings=warnings
            )

        # STAGE 11 — HIGH-RISK ACTIONS
        if has_high_risk:
            return PlanValidationResult(
                is_valid=True,
                is_safe=True,
                can_execute=False,
                requires_confirmation=True,
                status=PlanValidationStatus.HIGH_RISK.value,
                risk_level="HIGH_RISK",
                message="Plan contains high-risk system actions requiring explicit confirmation.",
                blocked_reason=None,
                invalid_steps=[],
                warnings=warnings
            )

        # STAGE 12 — CONFIRMATION-REQUIRED ACTIONS
        if has_confirmation_req:
            return PlanValidationResult(
                is_valid=True,
                is_safe=True,
                can_execute=False,
                requires_confirmation=True,
                status=PlanValidationStatus.CONFIRMATION_REQUIRED.value,
                risk_level=effective_risk_level,
                message="Plan requires user confirmation prior to execution.",
                blocked_reason=None,
                invalid_steps=[],
                warnings=warnings
            )

        # EXECUTION READINESS: Structurally valid, safe, low-risk, no confirmation required
        return PlanValidationResult(
            is_valid=True,
            is_safe=True,
            can_execute=True,
            requires_confirmation=False,
            status=PlanValidationStatus.VALID.value,
            risk_level=effective_risk_level,
            message="Plan is valid and safe for execution.",
            blocked_reason=None,
            invalid_steps=[],
            warnings=warnings
        )

    def _validate_step_parameters(self, step: TaskStep) -> Tuple[bool, Optional[str]]:
        """
        Validates parameter requirements for a single TaskStep.
        """
        intent_str = str(step.intent.value if isinstance(step.intent, AssistantIntent) else step.intent).upper()
        params = step.parameters or {}
        target = step.target or ""

        if intent_str in ("OPEN_APPLICATION", "CLOSE_APPLICATION"):
            app = target or params.get("target") or params.get("application") or params.get("app_name")
            if not app or not str(app).strip():
                return False, f"Missing application target for {intent_str}"

        elif intent_str == "SEARCH":
            query = params.get("query") or target
            if not query or not str(query).strip():
                return False, "Missing search query for SEARCH"

        elif intent_str == "OPEN_URL":
            url_val = target or params.get("url") or params.get("target")
            if not url_val or not str(url_val).strip():
                return False, "Missing URL parameter for OPEN_URL"

        elif intent_str == "DOWNLOAD":
            res = target or params.get("target") or params.get("filename") or params.get("url")
            if not res or not str(res).strip():
                return False, "Missing target/filename/url for DOWNLOAD"

        elif intent_str == "UPLOAD":
            res = target or params.get("target") or params.get("source") or params.get("file")
            if not res or not str(res).strip():
                return False, "Missing source file/target for UPLOAD"

        elif intent_str == "OPEN_FILE":
            res = target or params.get("target") or params.get("file") or params.get("file_path")
            if not res or not str(res).strip():
                return False, "Missing file target for OPEN_FILE"

        elif intent_str == "CREATE_FOLDER":
            res = target or params.get("target") or params.get("folder_name") or params.get("name")
            if not res or not str(res).strip():
                return False, "Missing folder_name for CREATE_FOLDER"

        elif intent_str == "CREATE_FILE":
            res = target or params.get("target") or params.get("filename") or params.get("file_name")
            if not res or not str(res).strip():
                return False, "Missing filename/target for CREATE_FILE"

        elif intent_str == "RENAME_FILE":
            tgt = target or params.get("target") or params.get("old_name") or params.get("file_path")
            new_name = params.get("new_name") or params.get("destination")
            if not tgt or not str(tgt).strip():
                return False, "Missing target file for RENAME_FILE"
            if not new_name or not str(new_name).strip():
                return False, "Missing new_name parameter for RENAME_FILE"

        elif intent_str == "MOVE_FILE":
            tgt = target or params.get("target") or params.get("source") or params.get("file")
            dest = params.get("destination") or params.get("dest") or params.get("destination_folder")
            if not tgt or not str(tgt).strip():
                return False, "Missing target file for MOVE_FILE"
            if not dest or not str(dest).strip():
                return False, "Missing destination parameter for MOVE_FILE"

        return True, None

    def _detect_circular_dependencies(
        self, steps: List[TaskStep], step_map: Dict[str, TaskStep]
    ) -> Set[str]:
        """
        Detects step_ids involved in circular dependencies using Depth First Search.
        """
        cyclic_steps: Set[str] = set()
        adj: Dict[str, List[str]] = {step.step_id: list(step.dependencies) for step in steps}

        def dfs(node: str, visited: Set[str], rec_stack: Set[str]) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for dep in adj.get(node, []):
                if dep not in step_map:
                    continue
                if dep not in visited:
                    if dfs(dep, visited, rec_stack):
                        cyclic_steps.add(node)
                        return True
                elif dep in rec_stack:
                    cyclic_steps.add(node)
                    cyclic_steps.add(dep)
                    return True

            rec_stack.remove(node)
            return False

        for step in steps:
            visited: Set[str] = set()
            rec_stack: Set[str] = set()
            dfs(step.step_id, visited, rec_stack)

        return cyclic_steps
