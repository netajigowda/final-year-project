"""
BrowserRegistry Implementation for Part 21 — JARVIS Controlled Browser Automation.
Maintains a deterministic allowlist of approved web browsers and resolves aliases safely.
PURE REGISTRY MODEL ONLY — NO DIRECT UNRESTRICTED OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

import logging
from typing import Dict, List, Optional
from browser.browser_definition import BrowserDefinition

logger = logging.getLogger("MultimodalControl")


class BrowserRegistry:
    """
    Deterministic allowlist registry for approved desktop web browsers.
    """

    def __init__(self, populate_defaults: bool = True) -> None:
        """
        Initialize BrowserRegistry.
        """
        # canonical_name_lower -> BrowserDefinition
        self._registry: Dict[str, BrowserDefinition] = {}
        # alias_lower -> canonical_name_lower
        self._alias_map: Dict[str, str] = {}

        if populate_defaults:
            self.reset_to_defaults()

    def reset_to_defaults(self) -> None:
        """
        Populate registry with standard approved default web browsers for Windows.
        """
        self.clear()
        defaults = [
            BrowserDefinition(
                name="Chrome",
                browser_type="chromium",
                aliases=["chrome", "google chrome", "google-chrome", "browser"],
                platform="windows",
                requires_confirmation=False,
                supports_headless=True,
                enabled=True,
                metadata={"channel": "chrome"},
            ),
            BrowserDefinition(
                name="Edge",
                browser_type="chromium",
                aliases=["edge", "msedge", "microsoft edge"],
                platform="windows",
                requires_confirmation=False,
                supports_headless=True,
                enabled=True,
                metadata={"channel": "msedge"},
            ),
            BrowserDefinition(
                name="Firefox",
                browser_type="firefox",
                aliases=["firefox", "mozilla firefox"],
                platform="windows",
                requires_confirmation=False,
                supports_headless=True,
                enabled=True,
                metadata={},
            ),
        ]
        for b_def in defaults:
            self.register(b_def)

    def register(self, browser_def: BrowserDefinition) -> None:
        """
        Registers a BrowserDefinition in the allowlist.

        Raises:
            ValueError: If browser_def is invalid or alias collides with another registered browser.
        """
        if not isinstance(browser_def, BrowserDefinition):
            raise ValueError("Must provide a valid BrowserDefinition instance.")

        key = browser_def.name.lower()

        # Check alias collisions
        for alias in browser_def.aliases:
            if alias in self._alias_map and self._alias_map[alias] != key:
                existing_app = self._alias_map[alias]
                raise ValueError(
                    f"Alias collision: Alias '{alias}' is already registered to browser '{existing_app}'."
                )

        self._registry[key] = browser_def
        for alias in browser_def.aliases:
            self._alias_map[alias] = key

        logger.info(f"BrowserRegistry registered: '{browser_def.name}' (aliases: {browser_def.aliases})")

    def resolve(self, name_or_alias: str) -> Optional[BrowserDefinition]:
        """
        Resolves a name or alias query to an approved BrowserDefinition.
        Returns None if no match is found or if the browser is disabled.
        """
        if not name_or_alias or not isinstance(name_or_alias, str):
            return None

        clean_query = name_or_alias.strip().lower()

        # Direct canonical key match
        if clean_query in self._registry:
            b_def = self._registry[clean_query]
            return b_def if b_def.enabled else None

        # Alias map match
        if clean_query in self._alias_map:
            canonical_key = self._alias_map[clean_query]
            b_def = self._registry[canonical_key]
            return b_def if b_def.enabled else None

        return None

    def get(self, name: str) -> Optional[BrowserDefinition]:
        """
        Retrieves BrowserDefinition by canonical name.
        """
        if not name or not isinstance(name, str):
            return None
        return self._registry.get(name.strip().lower())

    def is_allowed(self, name_or_alias: str) -> bool:
        """
        Returns True if query resolves to an active, allowed browser.
        """
        b_def = self.resolve(name_or_alias)
        return b_def is not None and b_def.enabled

    def list_enabled(self) -> List[BrowserDefinition]:
        """
        Returns list of all enabled BrowserDefinitions.
        """
        return [b for b in self._registry.values() if b.enabled]

    def remove(self, name: str) -> bool:
        """
        Removes a browser from the registry by canonical name.
        """
        if not name or not isinstance(name, str):
            return False

        key = name.strip().lower()
        if key in self._registry:
            b_def = self._registry.pop(key)
            aliases_to_remove = [k for k, v in self._alias_map.items() if v == key]
            for a in aliases_to_remove:
                del self._alias_map[a]
            logger.info(f"BrowserRegistry removed: '{b_def.name}'")
            return True

        return False

    def clear(self) -> None:
        """
        Clears all browsers from the registry.
        """
        self._registry.clear()
        self._alias_map.clear()
