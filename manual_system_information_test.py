"""
Manual System Information Test Script for Part 23 — JARVIS System Information & Computer State Awareness.
Queries actual machine metrics in a safe, read-only manner.

READ-ONLY TEST — NO SYSTEM MODIFICATIONS ARE PERFORMED.
"""

import os
import sys
from pathlib import Path

# Ensure root workspace is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from file.file_policy import FilePolicy
from system.system_controller import SystemController
from system.system_definition import SystemDefinition, SystemOperation
from system.system_policy import SystemPolicy


def run_manual_system_test():
    print("=" * 80)
    print("      JARVIS PART 23 — MANUAL READ-ONLY SYSTEM INFORMATION TEST")
    print("=" * 80)
    print("READ-ONLY TEST — NO SYSTEM MODIFICATIONS ARE PERFORMED.")
    print("-" * 80)

    base_dir = Path(os.getcwd()).resolve()
    file_policy = FilePolicy(base_dir=base_dir)
    system_policy = SystemPolicy(file_policy=file_policy)
    controller = SystemController(policy=system_policy, file_policy=file_policy)

    print("\n1. CPU USAGE:")
    r1 = controller.execute(SystemDefinition(operation=SystemOperation.CPU_USAGE))
    print(f"   {r1.message}")

    print("\n2. RAM USAGE & MEMORY METRICS:")
    r2 = controller.execute(SystemDefinition(operation=SystemOperation.MEMORY_USAGE))
    r3 = controller.execute(SystemDefinition(operation=SystemOperation.MEMORY_TOTAL))
    r4 = controller.execute(SystemDefinition(operation=SystemOperation.MEMORY_AVAILABLE))
    print(f"   - Used: {r2.value} GB")
    print(f"   - Total: {r3.value} GB")
    print(f"   - Available: {r4.value} GB")

    print("\n3. BATTERY STATUS:")
    r5 = controller.execute(SystemDefinition(operation=SystemOperation.BATTERY_STATUS))
    print(f"   {r5.message}")

    print("\n4. DISK USAGE:")
    r6 = controller.execute(SystemDefinition(operation=SystemOperation.DISK_USAGE, target=str(base_dir)))
    print(f"   {r6.message}")

    print("\n5. OPERATING SYSTEM:")
    r7 = controller.execute(SystemDefinition(operation=SystemOperation.OS_INFORMATION))
    print(f"   {r7.message}")

    print("\n6. HOSTNAME:")
    r8 = controller.execute(SystemDefinition(operation=SystemOperation.HOSTNAME))
    print(f"   {r8.message}")

    print("\n7. CPU CORES:")
    r9 = controller.execute(SystemDefinition(operation=SystemOperation.CPU_CORE_COUNT))
    print(f"   {r9.message}")

    print("\n8. ACTIVE APPLICATION:")
    r10 = controller.execute(SystemDefinition(operation=SystemOperation.ACTIVE_APPLICATION))
    print(f"   {r10.message}")

    print("\n9. NETWORK STATUS:")
    r11 = controller.execute(SystemDefinition(operation=SystemOperation.NETWORK_STATUS))
    print(f"   {r11.message}")

    print("\n10. FOLDER CONTENTS (Workspace Root):")
    r12 = controller.execute(SystemDefinition(operation=SystemOperation.FOLDER_CONTENTS, target=str(base_dir)))
    print(f"   {r12.message}")

    print("\n" + "=" * 80)
    print("   [SUCCESS] READ-ONLY MANUAL SYSTEM INFORMATION TEST COMPLETED CLEANLY.")
    print("=" * 80)


if __name__ == "__main__":
    run_manual_system_test()
