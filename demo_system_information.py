"""
Demo Script for Part 23 — Read-Only System Information & Computer State Awareness.
Demonstrates 12 system information query scenarios including path safety and multilingual intent parsing.
STRICTLY READ-ONLY — NO SYSTEM MODIFICATIONS ARE PERFORMED.
"""

import os
import sys
from pathlib import Path

# Ensure root workspace is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from action.action_executor import ActionExecutor
from assistant.natural_language_parser import NaturalLanguageParser
from file.file_policy import FilePolicy
from multilingual.language import Language
from multilingual.language_normalizer import LanguageNormalizer
from safety.validation_result import ValidationResult
from system.system_controller import SystemController
from system.system_definition import SystemDefinition, SystemOperation
from system.system_policy import SystemPolicy


def run_system_information_demo():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
        except Exception:
            pass

    print("=" * 80)
    print("    JARVIS PART 23 — READ-ONLY SYSTEM INFORMATION & COMPUTER STATE DEMO")
    print("=" * 80)
    print("STRICT READ-ONLY GUARANTEE: NO OS MODIFICATIONS OR ACTION MUTATIONS ARE PERFORMED.")
    print("-" * 80)

    base_dir = Path(os.getcwd()).resolve()
    file_policy = FilePolicy(base_dir=base_dir)
    system_policy = SystemPolicy(file_policy=file_policy)
    controller = SystemController(policy=system_policy, file_policy=file_policy)
    action_executor = ActionExecutor(system_controller=controller)
    nlp_parser = NaturalLanguageParser()
    normalizer = LanguageNormalizer()

    # 1. CPU Usage
    print("\n--- DEMO 1: CPU Usage ---")
    res1 = controller.execute(SystemDefinition(operation=SystemOperation.CPU_USAGE))
    print(f"[OK] CPU Usage: {res1.value}{res1.unit} | Message: '{res1.message}'")

    # 2. RAM Usage
    print("\n--- DEMO 2: RAM Usage ---")
    res2 = controller.execute(SystemDefinition(operation=SystemOperation.MEMORY_USAGE))
    print(f"[OK] RAM Usage: {res2.value} {res2.unit} | Message: '{res2.message}'")

    # 3. Battery Status
    print("\n--- DEMO 3: Battery Status ---")
    res3 = controller.execute(SystemDefinition(operation=SystemOperation.BATTERY_STATUS))
    print(f"[OK] Battery Status: {res3.value} | Message: '{res3.message}'")

    # 4. Storage / Disk Usage
    print("\n--- DEMO 4: Disk Usage (Allowed Workspace Root) ---")
    res4 = controller.execute(SystemDefinition(operation=SystemOperation.DISK_USAGE, target=str(base_dir)))
    print(f"[OK] Free Storage: {res4.value} {res4.unit} | Message: '{res4.message}'")

    # 5. OS Information
    print("\n--- DEMO 5: OS Information ---")
    res5 = controller.execute(SystemDefinition(operation=SystemOperation.OS_INFORMATION))
    print(f"[OK] OS Info: {res5.value} | Message: '{res5.message}'")

    # 6. Hostname
    print("\n--- DEMO 6: Hostname ---")
    res6 = controller.execute(SystemDefinition(operation=SystemOperation.HOSTNAME))
    print(f"[OK] Computer Hostname: '{res6.value}' | Message: '{res6.message}'")

    # 7. CPU Cores
    print("\n--- DEMO 7: CPU Core Count ---")
    res7 = controller.execute(SystemDefinition(operation=SystemOperation.CPU_CORE_COUNT))
    print(f"[OK] Logical Cores: {res7.value} {res7.unit} | Message: '{res7.message}'")

    # 8. Active Application
    print("\n--- DEMO 8: Active Application ---")
    res8 = controller.execute(SystemDefinition(operation=SystemOperation.ACTIVE_APPLICATION))
    print(f"[OK] Foreground App: '{res8.value}' | Message: '{res8.message}'")

    # 9. Network Connection Status
    print("\n--- DEMO 9: Network Connection Status ---")
    res9 = controller.execute(SystemDefinition(operation=SystemOperation.NETWORK_STATUS))
    print(f"[OK] Network State: {res9.value} | Message: '{res9.message}'")

    # 10. Folder Contents
    print("\n--- DEMO 10: Folder Contents (Allowed Workspace Root) ---")
    res10 = controller.execute(SystemDefinition(operation=SystemOperation.FOLDER_CONTENTS, target=str(base_dir)))
    print(f"[OK] Workspace Item Count: {res10.value} {res10.unit} | Message: '{res10.message}'")

    # 11. Invalid / Traversal Path Rejection
    print("\n--- DEMO 11: Invalid Path Rejection (C:\\Windows\\System32) ---")
    bad_path = str(base_dir / ".." / ".." / "Windows" / "System32")
    res11 = controller.execute(SystemDefinition(operation=SystemOperation.FOLDER_CONTENTS, target=bad_path))
    print(f"[OK] Policy Enforcement: success={res11.success} | Error: '{res11.error}'")

    # 12. Multilingual Semantic Mapping
    print("\n--- DEMO 12: Multilingual Semantic Mapping ---")
    multilingual_queries = [
        ("Telugu", "నా బ్యాటరీ ఎంత శాతం ఉంది", Language.TELUGU),
        ("Hindi", "मेरी बैटरी कितने प्रतिशत है", Language.HINDI),
        ("Kannada", "ನನ್ನ ಬ್ಯಾಟರಿ ಎಷ್ಟು ಶೇಕಡಾ ಇದೆ", Language.KANNADA),
        ("Tamil", "என் பேட்டரி எவ்வளவு சதவீதம் உள்ளது", Language.TAMIL),
    ]
    for lang_name, phrase, lang_enum in multilingual_queries:
        norm_text = normalizer.normalize(phrase, lang_enum)
        nlp_req = nlp_parser.parse_single_clause(norm_text)
        print(f"  [{lang_name}] '{phrase}' -> Norm: '{norm_text}' -> Intent: {nlp_req.intent}")

    print("\n" + "=" * 80)
    print("     JARVIS PART 23 SYSTEM INFORMATION DEMO COMPLETED SUCCESSFULLY")
    print("=" * 80)


if __name__ == "__main__":
    run_system_information_demo()
