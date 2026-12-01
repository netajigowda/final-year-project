"""
SystemVerifier Implementation for Part 23 — Read-Only System Information & Computer State Awareness.
Verifies accuracy, bounds, and privacy compliance of SystemResult objects prior to response return.
"""

import logging
from typing import Tuple
from system.system_result import SystemResult

logger = logging.getLogger("MultimodalControl")


class SystemVerifier:
    """
    Verification engine for system state query results.
    Guarantees response bounds, format compliance, and privacy safety.
    """

    def verify_result(self, result: SystemResult) -> Tuple[bool, str]:
        """
        Validates SystemResult object for valid ranges, structure, and privacy safety.
        """
        if not result.success:
            return True, "Operation reported failure (verification bypassed)."

        op = str(result.operation).upper()

        # Sanitize / Privacy Check
        forbidden_terms = ["password", "token", "secret", "cookie", "private_key", "wifi_key"]
        res_str = str(result.value).lower() + str(result.message).lower()
        for term in forbidden_terms:
            if term in res_str:
                return False, f"PRIVACY_VIOLATION: Result contains sensitive term '{term}'."

        # Numeric Range Verification
        if op == "CPU_USAGE" or op == "MEMORY_USAGE":
            if isinstance(result.value, (int, float)):
                if not (0.0 <= result.value <= 100.0):
                    return False, f"VERIFICATION_FAILED: Metric percentage {result.value} out of range [0, 100]."

        elif op in ("MEMORY_TOTAL", "MEMORY_AVAILABLE"):
            if isinstance(result.value, (int, float)):
                if result.value < 0:
                    return False, f"VERIFICATION_FAILED: Memory metric {result.value} cannot be negative."

        elif op == "CPU_CORE_COUNT":
            if isinstance(result.value, int):
                if result.value < 1:
                    return False, f"VERIFICATION_FAILED: Core count {result.value} must be >= 1."

        elif op == "BATTERY_STATUS":
            if isinstance(result.value, (int, float)):
                if not (0.0 <= result.value <= 100.0):
                    return False, f"VERIFICATION_FAILED: Battery percentage {result.value} out of range [0, 100]."

        elif op == "NETWORK_STATUS":
            valid_states = {"CONNECTED", "DISCONNECTED", "UNKNOWN"}
            if str(result.value).upper() not in valid_states:
                return False, f"VERIFICATION_FAILED: Network state '{result.value}' is not recognized."

        return True, "System result verified successfully."
