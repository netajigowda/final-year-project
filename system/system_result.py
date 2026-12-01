"""
SystemResult Implementation for Part 23 — Read-Only System Information & Computer State Awareness.
Defines structured result contract for system metrics and state responses.
"""

import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Union
from system.system_definition import SystemOperation


@dataclass
class SystemResult:
    """
    Structured outcome data container for system state queries.
    """
    success: bool
    operation: str
    value: Any = None
    unit: str = ""
    message: str = ""
    executed: bool = True
    verified: bool = True
    error: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes SystemResult into a clean dictionary.
        """
        return {
            "success": self.success,
            "operation": str(self.operation),
            "value": self.value,
            "unit": self.unit,
            "message": self.message,
            "executed": self.executed,
            "verified": self.verified,
            "error": self.error,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }
