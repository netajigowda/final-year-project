"""
Demo script for Part 22 — JARVIS Controlled File, Folder & Download Automation.
Demonstrates workspace path policy enforcement, path traversal rejection, safe file/folder operations,
confirmation gating, multi-step download & move plans, and post-execution verification.
SAFE BY DEFAULT — OPERATES IN SIMULATED DRY-RUN MODE WITHOUT UNRESTRICTED OS ACCESS.
"""

import tempfile
from pathlib import Path

from action.action_executor import ActionExecutor
from application.application_controller import ApplicationController
from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager
from authentication.user import User
from authentication.user_role import UserRole
from browser.browser_controller import BrowserController
from confirmation.confirmation_manager import ConfirmationManager
from execution.task_executor import TaskExecutor
from file.file_controller import FileController
from file.file_policy import FilePolicy
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep
from safety.plan_safety_gate import PlanSafetyGate
from safety.validation_result import ValidationResult


def run_demo() -> None:
    print("=" * 80)
    print("     JARVIS DEMO: PART 22 — FILE, FOLDER & DOWNLOAD AUTOMATION")
    print("=" * 80)

    # Temporary demo base workspace directory
    demo_tmp = tempfile.TemporaryDirectory()
    base_dir = Path(demo_tmp.name).resolve()

    # Initialize Policy and Controllers in safe simulated mode
    file_policy = FilePolicy(
        base_dir=base_dir,
        config={"allowed_roots": [str(base_dir)], "download_directory": str(base_dir / "downloads")},
    )
    file_controller = FileController(
        policy=file_policy,
        config={"enabled": True, "real_actions_enabled": False},
    )
    app_controller = ApplicationController(
        config={"enabled": True, "real_actions_enabled": False},
        availability_checker=lambda app: True,
    )
    browser_controller = BrowserController(
        config={"enabled": True, "real_actions_enabled": False},
    )
    action_executor = ActionExecutor(
        config={"enabled": True},
        application_controller=app_controller,
        browser_controller=browser_controller,
        file_controller=file_controller,
    )

    safety_gate = PlanSafetyGate()
    authz_mgr = AuthorizationManager()

    auth_mgr = AuthenticationManager(min_confidence=0.70)
    auth_mgr.register_owner("owner_1", "JARVIS Owner", {"token": "secret_token"})
    auth_mgr.authenticate({"user_id": "owner_1", "token": "secret_token", "simulated_confidence": 0.95})
    owner = auth_mgr.get_current_user()

    guest = User(user_id="guest_1", display_name="Guest User", role=UserRole.GUEST)
    conf_mgr = ConfirmationManager(timeout_seconds=30.0)

    task_executor = TaskExecutor(
        action_executor=action_executor,
        plan_safety_gate=safety_gate,
        authorization_manager=authz_mgr,
        confirmation_manager=conf_mgr,
    )

    # Demo 1: Create Folder
    print("\n--- DEMO 1: Create Folder ---")
    val_cf = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="CREATE_FOLDER")
    act_cf = action_executor.execute(val_cf, parameters={"folder_name": "Projects"})
    print(f"[OK] Create Folder Result: success={act_cf.success}, executed={act_cf.executed}")
    print(f"     Message: '{act_cf.message}'")

    # Demo 2: Create File
    print("\n--- DEMO 2: Create File ---")
    val_file = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="CREATE_FILE")
    act_file = action_executor.execute(val_file, parameters={"filename": "notes.txt", "content": "JARVIS Notes"})
    print(f"[OK] Create File Result: success={act_file.success}, message='{act_file.message}'")

    # Demo 3: Find File
    print("\n--- DEMO 3: Find File ---")
    val_find = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="FIND_FILE")
    act_find = action_executor.execute(val_find, target="notes.txt", parameters={"query": "notes.txt"})
    print(f"[OK] Find File Result: success={act_find.success}, message='{act_find.message}'")

    # Demo 4: Rename File
    print("\n--- DEMO 4: Rename File ---")
    val_ren = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="RENAME_FILE")
    act_ren = action_executor.execute(val_ren, target="notes.txt", parameters={"old_name": "notes.txt", "new_name": "project_notes.txt"})
    print(f"[OK] Rename File Result: success={act_ren.success}, message='{act_ren.message}'")

    # Demo 5: Copy File
    print("\n--- DEMO 5: Copy File ---")
    val_cp = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="COPY_FILE")
    act_cp = action_executor.execute(val_cp, target="project_notes.txt", parameters={"source": "project_notes.txt", "destination": "Backup"})
    print(f"[OK] Copy File Result: success={act_cp.success}, message='{act_cp.message}'")

    # Demo 6: Move File
    print("\n--- DEMO 6: Move File ---")
    val_mv = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="MOVE_FILE")
    act_mv = action_executor.execute(val_mv, target="project_notes.txt", parameters={"source": "project_notes.txt", "destination": "Projects"})
    print(f"[OK] Move File Result: success={act_mv.success}, message='{act_mv.message}'")

    # Demo 7: Download File
    print("\n--- DEMO 7: Download File ---")
    val_dl = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="DOWNLOAD")
    act_dl = action_executor.execute(val_dl, target="https://example.com/document.pdf", parameters={"url": "https://example.com/document.pdf"})
    print(f"[OK] Download Result: success={act_dl.success}, message='{act_dl.message}'")

    # Demo 8: Open File
    print("\n--- DEMO 8: Open File ---")
    val_open = ValidationResult(is_valid=True, is_safe=True, requires_confirmation=False, intent="OPEN_FILE")
    act_open = action_executor.execute(val_open, target="Projects/project_notes.txt", parameters={"file_path": "Projects/project_notes.txt"})
    print(f"[OK] Open File Result: success={act_open.success}, message='{act_open.message}'")

    # Demo 9: Multi-Step Task: Download + Move
    print("\n--- DEMO 9: Multi-Step Task (Download & Move) ---")
    plan_multi = TaskPlan(plan_id="plan_dl_move", status="READY")
    plan_multi.add_step(TaskStep(
        step_id="step_dl",
        order=1,
        intent=AssistantIntent.DOWNLOAD.value,
        target="https://example.com/report.pdf",
        parameters={"url": "https://example.com/report.pdf", "filename": "report.pdf"},
        risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
    ))
    plan_multi.add_step(TaskStep(
        step_id="step_move",
        order=2,
        intent=AssistantIntent.MOVE_FILE.value,
        target="report.pdf",
        parameters={"source": "downloads/report.pdf", "destination": "Projects"},
        dependencies=["step_dl"],
        risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
    ))

    req, _ = conf_mgr.request_confirmation(plan_multi, owner)
    conf_mgr.approve_confirmation(req.confirmation_id, owner.user_id, plan_multi)
    res_multi = task_executor.execute_plan(plan_multi, owner, confirmation_id=req.confirmation_id)
    print(f"[OK] Multi-Step Task Result: state='{res_multi.state}', completed_steps={res_multi.completed_steps}")

    # Demo 10: Path Traversal Rejection
    print("\n--- DEMO 10: Path Traversal Rejection ---")
    bad_target = base_dir / ".." / ".." / "Windows" / "System32" / "cmd.exe"
    res_bad = file_controller.open_file(bad_target)
    print(f"[OK] Path Traversal Result: success={res_bad.success}, error='{res_bad.error}'")
    print(f"     Status Message: '{res_bad.message}'")

    # Demo 11: Confirmation Requirement for File Operations
    print("\n--- DEMO 11: Confirmation Requirement for RENAME_FILE ---")
    plan_ren = TaskPlan(plan_id="plan_ren_demo", status="READY")
    plan_ren.add_step(TaskStep(
        step_id="step_ren",
        order=1,
        intent=AssistantIntent.RENAME_FILE.value,
        target="report.pdf",
        parameters={"old_name": "report.pdf", "new_name": "final_report.pdf"},
        risk_level=RiskLevel.CONFIRMATION_REQUIRED.value,
    ))
    res_unconf = task_executor.execute_plan(plan_ren, owner)
    print(f"[OK] Unconfirmed Execution State: '{res_unconf.state}' (success={res_unconf.success})")

    demo_tmp.cleanup()

    print("\n" + "=" * 80)
    print("     JARVIS PART 22 DEMO COMPLETED SUCCESSFULLY")
    print("=" * 80)


if __name__ == "__main__":
    run_demo()
