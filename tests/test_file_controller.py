"""
Comprehensive unit test suite for FileController, FilePolicy, ActionExecutor, and TaskExecutor integration (Part 22).
Verifies path safety, path traversal prevention, dangerous extension blocking, dry-run & real action modes,
confirmation gating, authorization, multi-step dependency enforcement, and static AST security rules.
"""

import ast
import inspect
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from action.action_executor import ActionExecutor
from action.action_result import ActionResult
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from execution.execution_state import ExecutionState
from execution.task_executor import TaskExecutor
from file.file_controller import FileController
from file.file_policy import FilePolicy
from file.file_result import FileResult
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.validation_result import ValidationResult


class TestFileController(unittest.TestCase):
    """
    Test suite for FileController execution engine and JARVIS architecture integration.
    """

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name).resolve()

        self.policy = FilePolicy(
            base_dir=self.base_path,
            config={"allowed_roots": [str(self.base_path)], "download_directory": str(self.base_path / "downloads")},
        )
        self.controller = FileController(
            policy=self.policy,
            config={"enabled": True, "real_actions_enabled": False},
        )
        self.action_executor = ActionExecutor(
            config={"enabled": True},
            file_controller=self.controller,
        )

        self.safety_gate = PlanSafetyGate()
        self.authz_mgr = AuthorizationManager()

        self.auth_mgr = AuthenticationManager(min_confidence=0.70)
        self.auth_mgr.register_owner("owner_1", "Owner User", {"token": "secret"})
        self.auth_mgr.authenticate({"user_id": "owner_1", "token": "secret", "simulated_confidence": 0.95})
        self.owner = self.auth_mgr.get_current_user()

        self.conf_mgr = ConfirmationManager(timeout_seconds=30.0)

        self.task_executor = TaskExecutor(
            action_executor=self.action_executor,
            plan_safety_gate=self.safety_gate,
            authorization_manager=self.authz_mgr,
            confirmation_manager=self.conf_mgr,
        )

    def tearDown(self):
        self.tmp_dir.cleanup()

    # 1. Create Folder (Simulated Dry-Run)
    def test_01_create_folder_simulated(self):
        res = self.controller.create_folder("Projects")
        self.assertTrue(res.success)
        self.assertEqual(res.operation, "CREATE_FOLDER")
        self.assertTrue(res.executed)
        self.assertTrue(res.verified)

    # 2. Create Folder (Real Action Mode)
    def test_02_create_folder_real(self):
        ctrl_real = FileController(
            policy=self.policy,
            config={"enabled": True, "real_actions_enabled": True},
        )
        res = ctrl_real.create_folder("ProjectsReal")
        self.assertTrue(res.success)
        self.assertTrue(Path(res.path).exists())
        self.assertTrue(Path(res.path).is_dir())

    # 3. Create File (Simulated & Real)
    def test_03_create_file_real(self):
        ctrl_real = FileController(
            policy=self.policy,
            config={"enabled": True, "real_actions_enabled": True},
        )
        res = ctrl_real.create_file("notes.txt", content="Hello JARVIS")
        self.assertTrue(res.success)
        self.assertTrue(Path(res.path).exists())
        self.assertEqual(Path(res.path).read_text(encoding="utf-8"), "Hello JARVIS")

    # 4. Dangerous Extension Rejection for Create File
    def test_04_create_file_dangerous_extension_blocked(self):
        res = self.controller.create_file("malicious.exe")
        self.assertFalse(res.success)
        self.assertEqual(res.error, "DANGEROUS_EXTENSION")

    # 5. Dangerous Extension Rejection for Download
    def test_05_download_dangerous_extension_blocked(self):
        res = self.controller.download_file("https://example.com/virus.exe")
        self.assertFalse(res.success)
        self.assertEqual(res.error, "DANGEROUS_EXTENSION")

    # 6. Forbidden Scheme Rejection for Download
    def test_06_download_forbidden_scheme_blocked(self):
        res = self.controller.download_file("file:///C:/Windows/System32/cmd.exe")
        self.assertFalse(res.success)
        self.assertEqual(res.error, "FORBIDDEN_URL_SCHEME")

    # 7. Path Traversal Rejection
    def test_07_path_traversal_rejected(self):
        traversal_target = self.base_path / ".." / ".." / "Windows" / "System32" / "secret.txt"
        res = self.controller.open_file(traversal_target)
        self.assertFalse(res.success)
        self.assertEqual(res.error, "PATH_POLICY_VIOLATION")

    # 8. Find File
    def test_08_find_file(self):
        test_f = self.base_path / "target_search.txt"
        test_f.write_text("data", encoding="utf-8")
        res = self.controller.find_file("target_search")
        self.assertTrue(res.success)
        self.assertGreaterEqual(res.metadata.get("count", 0), 1)

    # 9. Copy File (Real Mode)
    def test_09_copy_file_real(self):
        ctrl_real = FileController(
            policy=self.policy,
            config={"enabled": True, "real_actions_enabled": True},
        )
        src = self.base_path / "src.txt"
        src.write_text("copy content", encoding="utf-8")
        dest_dir = self.base_path / "subfolder"
        dest_dir.mkdir(parents=True, exist_ok=True)

        res = ctrl_real.copy_file(src, dest_dir)
        self.assertTrue(res.success)
        self.assertTrue(Path(res.destination).exists())

    # 10. Move File (Real Mode)
    def test_10_move_file_real(self):
        ctrl_real = FileController(
            policy=self.policy,
            config={"enabled": True, "real_actions_enabled": True},
        )
        src = self.base_path / "move_me.txt"
        src.write_text("move data", encoding="utf-8")
        dest_dir = self.base_path / "dest_folder"
        dest_dir.mkdir(parents=True, exist_ok=True)

        res = ctrl_real.move_file(src, dest_dir)
        self.assertTrue(res.success)
        self.assertFalse(src.exists())
        self.assertTrue(Path(res.destination).exists())

    # 11. Rename File (Real Mode)
    def test_11_rename_file_real(self):
        ctrl_real = FileController(
            policy=self.policy,
            config={"enabled": True, "real_actions_enabled": True},
        )
        src = self.base_path / "old_name.txt"
        src.write_text("rename data", encoding="utf-8")

        res = ctrl_real.rename_file(src, "new_name.txt")
        self.assertTrue(res.success)
        self.assertFalse(src.exists())
        self.assertTrue(Path(res.destination).exists())

    # 12. Conflict On Existing File Without Overwrite
    def test_12_conflict_existing_file_no_overwrite(self):
        ctrl_real = FileController(
            policy=self.policy,
            config={"enabled": True, "real_actions_enabled": True},
        )
        src = self.base_path / "exists.txt"
        src.write_text("existing data", encoding="utf-8")

        res = ctrl_real.create_file("exists.txt", overwrite=False)
        self.assertFalse(res.success)
        self.assertEqual(res.error, "FILE_EXISTS_CONFLICT")

    # 13. ActionExecutor - CREATE_FOLDER
    def test_13_action_executor_create_folder(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="CREATE_FOLDER")
        act_res = self.action_executor.execute(val_res, parameters={"folder_name": "NewProject"})
        self.assertTrue(act_res.success)
        self.assertEqual(act_res.action, "CREATE_FOLDER")

    # 14. ActionExecutor - DOWNLOAD
    def test_14_action_executor_download(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="DOWNLOAD")
        act_res = self.action_executor.execute(val_res, parameters={"url": "https://example.com/data.pdf"})
        self.assertTrue(act_res.success)
        self.assertEqual(act_res.action, "DOWNLOAD")

    # 15. ActionExecutor - Missing Parameters Rejection
    def test_15_action_executor_missing_parameters(self):
        val_res = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="CREATE_FOLDER")
        act_res = self.action_executor.execute(val_res, parameters={})
        self.assertFalse(act_res.success)
        self.assertIn("MISSING_PARAMETER", act_res.message)

    # 16. Confirmation Gating for RENAME_FILE in TaskExecutor Flow
    def test_16_rename_file_requires_confirmation(self):
        plan = TaskPlan(plan_id="plan_rename_1", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.RENAME_FILE.value,
            target="report.txt",
            parameters={"old_name": "report.txt", "new_name": "new_report.txt"},
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        res_unconf = self.task_executor.execute_plan(plan, self.owner)
        self.assertFalse(res_unconf.success)
        self.assertEqual(res_unconf.state, ExecutionState.WAITING_CONFIRMATION.value)

    # 17. User Approves Confirmation for MOVE_FILE
    def test_17_user_approves_move_file_confirmation(self):
        plan = TaskPlan(plan_id="plan_move_appr", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.MOVE_FILE.value,
            target="report.pdf",
            parameters={"source": "report.pdf", "destination": str(self.base_path / "Projects")},
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.approve_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.task_executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertTrue(res.success)
        self.assertEqual(res.state, ExecutionState.COMPLETED.value)

    # 18. User Rejects Confirmation for DELETE/MOVE
    def test_18_user_rejects_confirmation(self):
        plan = TaskPlan(plan_id="plan_move_rej", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.MOVE_FILE.value,
            target="report.pdf",
            parameters={"source": "report.pdf", "destination": str(self.base_path / "Projects")},
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.reject_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.task_executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.WAITING_CONFIRMATION.value)

    # 19. Unauthorized Guest User Blocked from File Operations
    def test_19_unauthorized_user_blocked(self):
        guest = User(user_id="guest_1", display_name="Guest User", role=UserRole.GUEST)
        plan = TaskPlan(plan_id="plan_guest_file", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.CREATE_FOLDER.value,
            target="Projects",
            parameters={"folder_name": "Projects"},
        ))

        res = self.task_executor.execute_plan(plan, guest)
        self.assertFalse(res.success)
        self.assertEqual(res.state, ExecutionState.BLOCKED.value)

    # 20. Multi-Step Task: Download and Move (Step 1 succeeds -> Step 2 executes)
    def test_20_multi_step_download_and_move_success(self):
        plan = TaskPlan(plan_id="plan_multi_file_1", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.DOWNLOAD.value,
            target="https://example.com/document.pdf",
            parameters={"url": "https://example.com/document.pdf", "filename": "document.pdf"},
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))
        plan.add_step(TaskStep(
            step_id="s2",
            order=2,
            intent=AssistantIntent.MOVE_FILE.value,
            target="document.pdf",
            parameters={"source": str(self.base_path / "downloads" / "document.pdf"), "destination": str(self.base_path / "projects")},
            dependencies=["s1"],
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.approve_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.task_executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertTrue(res.success)
        self.assertEqual(res.completed_steps, 2)

    # 21. Multi-Step Task: Step 1 Failure Prevents Step 2 Execution
    def test_21_multi_step_step1_failure_prevents_step2(self):
        plan = TaskPlan(plan_id="plan_multi_fail", status="READY")
        plan.add_step(TaskStep(
            step_id="s1",
            order=1,
            intent=AssistantIntent.DOWNLOAD.value,
            target="file:///C:/Windows/System32/cmd.exe",
            parameters={"url": "file:///C:/Windows/System32/cmd.exe"},
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))
        plan.add_step(TaskStep(
            step_id="s2",
            order=2,
            intent=AssistantIntent.MOVE_FILE.value,
            target="cmd.exe",
            parameters={"source": "cmd.exe", "destination": "projects"},
            dependencies=["s1"],
            risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
        ))

        req, _ = self.conf_mgr.request_confirmation(plan, self.owner)
        self.conf_mgr.approve_confirmation(req.confirmation_id, self.owner.user_id, plan)

        res = self.task_executor.execute_plan(plan, self.owner, confirmation_id=req.confirmation_id)
        self.assertFalse(res.success)
        self.assertEqual(res.completed_steps, 0)
        self.assertEqual(res.state, ExecutionState.FAILED.value)

    # 22. Static AST Security Checks
    def test_22_static_ast_security_checks(self):
        import file.file_controller
        import file.file_definition
        import file.file_policy
        import file.file_result
        import file.file_verifier

        modules_to_check = [
            file.file_definition,
            file.file_result,
            file.file_policy,
            file.file_verifier,
            file.file_controller,
        ]

        forbidden_names = {"eval", "exec"}

        for mod in modules_to_check:
            source = inspect.getsource(mod)
            tree = ast.parse(source)

            for node in ast.walk(tree):
                # Check import subprocess
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotEqual(alias.name.split('.')[0], "subprocess", f"Forbidden import 'subprocess' in {mod.__name__}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        self.assertNotEqual(node.module.split('.')[0], "subprocess", f"Forbidden import 'subprocess' in {mod.__name__}")

                # Check os.system calls
                elif isinstance(node, ast.Attribute):
                    if isinstance(node.value, ast.Name) and node.value.id == "os" and node.attr == "system":
                        self.fail(f"Forbidden call 'os.system' found in {mod.__name__}")

                # Check eval / exec calls
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id in forbidden_names:
                        self.fail(f"Forbidden call '{node.func.id}' found in {mod.__name__}")


if __name__ == "__main__":
    unittest.main()
