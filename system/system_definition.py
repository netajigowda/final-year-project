"""
SystemDefinition Implementation for Part 23 — Read-Only System Information & Computer State Awareness.
Defines SystemOperation enum and SystemDefinition data structures.
PURE DATA MODEL ONLY — NO DIRECT OS SYSTEM CALLS OR EXECUTIONS.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional, Union


class SystemOperation(Enum):
    """
    Supported Read-Only System Information & State Awareness Operations.
    """
    CPU_USAGE = "CPU_USAGE"
    MEMORY_USAGE = "MEMORY_USAGE"
    MEMORY_TOTAL = "MEMORY_TOTAL"
    MEMORY_AVAILABLE = "MEMORY_AVAILABLE"
    BATTERY_STATUS = "BATTERY_STATUS"
    DISK_USAGE = "DISK_USAGE"
    OS_INFORMATION = "OS_INFORMATION"
    HOSTNAME = "HOSTNAME"
    CPU_CORE_COUNT = "CPU_CORE_COUNT"
    ACTIVE_APPLICATION = "ACTIVE_APPLICATION"
    NETWORK_STATUS = "NETWORK_STATUS"
    FOLDER_CONTENTS = "FOLDER_CONTENTS"
    SYSTEM_INFORMATION = "SYSTEM_INFORMATION"

    # System State Operations (Part 23)
    SYSTEM_LOCK = "SYSTEM_LOCK"
    SYSTEM_SLEEP = "SYSTEM_SLEEP"
    SYSTEM_RESTART = "SYSTEM_RESTART"
    SYSTEM_SHUTDOWN = "SYSTEM_SHUTDOWN"

    def __str__(self) -> str:
        return self.value


@dataclass
class SystemDefinition:
    """
    Structured data representation for a read-only system information request.
    """
    operation: Union[SystemOperation, str]
    target: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if isinstance(self.operation, str):
            try:
                self.operation = SystemOperation(self.operation)
            except ValueError:
                pass
