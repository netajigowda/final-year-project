"""
Manual Hardware / System Test Script for Part 22 — JARVIS Controlled File, Folder & Download Automation.
Enables real file system execution in a safe, isolated test workspace.

WARNING:
REAL FILE ACTIONS ARE DISABLED BY DEFAULT.
This script will ask for explicit user consent before enabling real_actions_enabled = True.
All operations are restricted strictly within the isolated './test_manual_workspace' directory.
"""

import os
import sys
from pathlib import Path

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from file.file_controller import FileController
from file.file_definition import FileDefinition
from file.file_policy import FilePolicy
from file.file_verifier import FileVerifier


def run_manual_file_tests():
    print("=" * 80)
    print("      JARVIS PART 22 — MANUAL FILE SYSTEM & DOWNLOAD CONTROL TEST")
    print("=" * 80)
    print("WARNING: REAL FILE ACTIONS ARE DISABLED BY DEFAULT.")
    print("This manual test will run real filesystem actions inside an isolated folder.")
    print("Directory: ./test_manual_workspace")
    print("-" * 80)

    response = input("Do you wish to enable REAL FILE ACTIONS for this test? (y/N): ").strip().lower()
    if response not in ("y", "yes"):
        print("\n[INFO] Real file actions were NOT enabled. Exiting manual test.")
        return

    # Setup isolated test workspace directory
    base_dir = Path(os.getcwd()).resolve()
    test_root = (base_dir / "test_manual_workspace").resolve()
    test_root.mkdir(parents=True, exist_ok=True)

    print(f"\n[INIT] Isolated Test Root: '{test_root}'")

    config = {
        "enabled": True,
        "real_actions_enabled": True,
        "allowed_roots": [str(test_root)],
        "download_directory": str(test_root / "downloads"),
        "overwrite_existing": True,
    }

    policy = FilePolicy(config=config, base_dir=base_dir)
    verifier = FileVerifier()
    controller = FileController(config=config, policy=policy, verifier=verifier)

    print("\n--- TEST 1: CREATE FOLDER ---")
    op_folder = FileDefinition(
        operation=FileOperation.CREATE_FOLDER,
        destination=test_root / "Projects",
        folder_name="Projects",
    )
    res_folder = controller.execute(op_folder)
    print(f"Result: success={res_folder.success}, executed={res_folder.executed}, verified={res_folder.verified}")
    print(f"Message: {res_folder.message}")

    print("\n--- TEST 2: CREATE FILE ---")
    op_file = FileDefinition(
        operation=FileOperation.CREATE_FILE,
        destination=test_root / "Projects" / "notes.txt",
        file_name="notes.txt",
    )
    res_file = controller.execute(op_file)
    print(f"Result: success={res_file.success}, executed={res_file.executed}, verified={res_file.verified}")
    print(f"Message: {res_file.message}")

    print("\n--- TEST 3: RENAME FILE ---")
    op_rename = FileDefinition(
        operation=FileOperation.RENAME_FILE,
        source=test_root / "Projects" / "notes.txt",
        destination=test_root / "Projects" / "renamed_notes.txt",
        file_name="renamed_notes.txt",
        overwrite=True,
    )
    res_rename = controller.execute(op_rename)
    print(f"Result: success={res_rename.success}, executed={res_rename.executed}, verified={res_rename.verified}")
    print(f"Message: {res_rename.message}")

    print("\n--- TEST 4: COPY FILE ---")
    op_copy = FileDefinition(
        operation=FileOperation.COPY_FILE,
        source=test_root / "Projects" / "renamed_notes.txt",
        destination=test_root / "copied_notes.txt",
        overwrite=True,
    )
    res_copy = controller.execute(op_copy)
    print(f"Result: success={res_copy.success}, executed={res_copy.executed}, verified={res_copy.verified}")
    print(f"Message: {res_copy.message}")

    print("\n--- TEST 5: MOVE FILE ---")
    op_move = FileDefinition(
        operation=FileOperation.MOVE_FILE,
        source=test_root / "copied_notes.txt",
        destination=test_root / "Projects" / "moved_notes.txt",
        overwrite=True,
    )
    res_move = controller.execute(op_move)
    print(f"Result: success={res_move.success}, executed={res_move.executed}, verified={res_move.verified}")
    print(f"Message: {res_move.message}")

    print("\n--- TEST 6: FIND FILE ---")
    op_find = FileDefinition(
        operation=FileOperation.FIND_FILE,
        file_name="moved_notes.txt",
    )
    res_find = controller.execute(op_find)
    print(f"Result: success={res_find.success}, matches={res_find.metadata.get('match_count', 0)}")
    for item in res_find.metadata.get("results", []):
        print(f"  - Found: {item['name']} at {item['path']}")

    print("\n--- TEST 7: DOWNLOAD SAFE TEST FILE ---")
    op_down = FileDefinition(
        operation=FileOperation.DOWNLOAD,
        url="https://www.w3.org/TR/PNG/iso_8859-1.txt",
        file_name="test_download.txt",
        overwrite=True,
    )
    res_down = controller.execute(op_down)
    print(f"Result: success={res_down.success}, path={res_down.path}")
    print(f"Message: {res_down.message}")

    print("\n--- TEST 8: VERIFY ALL OPERATIONAL RESULTS ---")
    all_passed = all([
        res_folder.success, res_folder.verified,
        res_file.success, res_file.verified,
        res_rename.success, res_rename.verified,
        res_copy.success, res_copy.verified,
        res_move.success, res_move.verified,
        res_find.success,
    ])
    if all_passed:
        print("\n[SUCCESS] All manual real filesystem actions completed and verified successfully!")
    else:
        print("\n[WARNING] One or more manual tests failed to verify.")

    print("=" * 80)


if __name__ == "__main__":
    run_manual_file_tests()
