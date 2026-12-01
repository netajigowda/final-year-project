"""
Application package initializer for Part 20 — JARVIS Application Control Engine.
Provides controlled desktop application management via ApplicationDefinition, ApplicationRegistry,
and ApplicationController.
PURE APPLICATION CONTROL ORCHESTRATION — NO SUBPROCESS, OS.SYSTEM, POWERSHELL, CMD, OR UNRESTRICTED COMMAND EXECUTION.
"""

from application.application_definition import ApplicationDefinition
from application.application_registry import ApplicationRegistry
from application.application_result import ApplicationResult
from application.application_controller import ApplicationController

__all__ = [
    "ApplicationDefinition",
    "ApplicationRegistry",
    "ApplicationResult",
    "ApplicationController",
]
