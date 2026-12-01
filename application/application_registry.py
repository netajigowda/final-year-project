"""
ApplicationRegistry Implementation for Part 20 — JARVIS Application Control.
Maintains a deterministic allowlist of approved desktop applications and resolves aliases safely.
PURE REGISTRY MODEL ONLY — NO DIRECT UNRESTRICTED OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

import logging
from typing import Dict, List, Optional
from application.application_definition import ApplicationDefinition

logger = logging.getLogger("MultimodalControl")


class ApplicationRegistry:
    """
    Deterministic allowlist registry for approved desktop applications.
    """

    def __init__(self, populate_defaults: bool = True) -> None:
        """
        Initialize ApplicationRegistry.
        """
        # canonical_name_lower -> ApplicationDefinition
        self._registry: Dict[str, ApplicationDefinition] = {}
        # alias_lower -> canonical_name_lower
        self._alias_map: Dict[str, str] = {}

        if populate_defaults:
            self.reset_to_defaults()

    def reset_to_defaults(self) -> None:
        """
        Populate registry with standard approved default desktop applications for Windows.
        """
        self.clear()
        defaults = [
            ApplicationDefinition(
                name="Chrome",
                launch_identifier="chrome",
                close_identifier="chrome.exe",
                aliases=["chrome", "google chrome", "google-chrome", "browser"],
                platform="windows",
                requires_confirmation=False,
                enabled=True,
            ),
            ApplicationDefinition(
                name="Edge",
                launch_identifier="msedge",
                close_identifier="msedge.exe",
                aliases=["edge", "msedge", "microsoft edge"],
                platform="windows",
                requires_confirmation=False,
                enabled=True,
            ),
            ApplicationDefinition(
                name="Firefox",
                launch_identifier="firefox",
                close_identifier="firefox.exe",
                aliases=["firefox", "mozilla firefox"],
                platform="windows",
                requires_confirmation=False,
                enabled=True,
            ),
            ApplicationDefinition(
                name="VS Code",
                launch_identifier="code",
                close_identifier="Code.exe",
                aliases=["vscode", "vs code", "visual studio code", "code"],
                platform="windows",
                requires_confirmation=False,
                enabled=True,
            ),
            ApplicationDefinition(
                name="Notepad",
                launch_identifier="notepad",
                close_identifier="notepad.exe",
                aliases=["notepad", "text editor"],
                platform="windows",
                requires_confirmation=False,
                enabled=True,
            ),
            ApplicationDefinition(
                name="Calculator",
                launch_identifier="calc",
                close_identifier="calculatorapp.exe",
                aliases=["calc", "calculator"],
                platform="windows",
                requires_confirmation=False,
                enabled=True,
            ),
        ]
        for app in defaults:
            self.register(app)

    def register(self, app_def: ApplicationDefinition) -> None:
        """
        Registers an ApplicationDefinition in the allowlist.

        Raises:
            ValueError: If app_def is invalid or alias collides with another registered application.
        """
        if not isinstance(app_def, ApplicationDefinition):
            raise ValueError("Must provide a valid ApplicationDefinition instance.")

        key = app_def.name.lower()

        # Check alias collisions
        for alias in app_def.aliases:
            if alias in self._alias_map and self._alias_map[alias] != key:
                existing_app = self._alias_map[alias]
                raise ValueError(
                    f"Alias collision: Alias '{alias}' is already registered to application '{existing_app}'."
                )

        self._registry[key] = app_def
        for alias in app_def.aliases:
            self._alias_map[alias] = key

        logger.info(f"ApplicationRegistry registered: '{app_def.name}' (aliases: {app_def.aliases})")

    def resolve(self, name_or_alias: str) -> Optional[ApplicationDefinition]:
        """
        Resolves a name or alias query to an approved ApplicationDefinition.
        Returns None if no match is found or if the application is disabled.
        """
        if not name_or_alias or not isinstance(name_or_alias, str):
            return None

        clean_query = name_or_alias.strip().lower()

        # Direct canonical key match
        if clean_query in self._registry:
            app = self._registry[clean_query]
            return app if app.enabled else None

        # Alias map match
        if clean_query in self._alias_map:
            canonical_key = self._alias_map[clean_query]
            app = self._registry[canonical_key]
            return app if app.enabled else None

        return None

    def get(self, name: str) -> Optional[ApplicationDefinition]:
        """
        Retrieves ApplicationDefinition by canonical name.
        """
        if not name or not isinstance(name, str):
            return None
        return self._registry.get(name.strip().lower())

    def is_allowed(self, name_or_alias: str) -> bool:
        """
        Returns True if query resolves to an active, allowed application.
        """
        app = self.resolve(name_or_alias)
        return app is not None and app.enabled

    def list_enabled(self) -> List[ApplicationDefinition]:
        """
        Returns list of all enabled ApplicationDefinitions.
        """
        return [app for app in self._registry.values() if app.enabled]

    def remove(self, name: str) -> bool:
        """
        Removes an application from the registry by canonical name.
        """
        if not name or not isinstance(name, str):
            return False

        key = name.strip().lower()
        if key in self._registry:
            app = self._registry.pop(key)
            aliases_to_remove = [k for k, v in self._alias_map.items() if v == key]
            for a in aliases_to_remove:
                del self._alias_map[a]
            logger.info(f"ApplicationRegistry removed: '{app.name}'")
            return True

        return False

    def clear(self) -> None:
        """
        Clears all applications from the registry.
        """
        self._registry.clear()
        self._alias_map.clear()
