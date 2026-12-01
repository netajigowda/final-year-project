"""
BrowserDefinition Model for Part 21 — JARVIS Controlled Browser Automation.
Encapsulates approved browser metadata, Playwright browser types, aliases, and platform settings.
PURE DATA MODEL ONLY — NO DIRECT UNRESTRICTED OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class BrowserDefinition:
    """
    Structured model defining an approved desktop browser for JARVIS automation control.

    Attributes:
        name (str): Canonical display name (e.g., "Chrome", "Edge", "Firefox").
        browser_type (str): Playwright browser engine type ("chromium", "msedge", "firefox", "webkit").
        aliases (List[str]): List of lowercased alias phrases.
        platform (str): Operating system platform ("windows").
        requires_confirmation (bool): True if launching/operating requires confirmation.
        supports_headless (bool): True if browser supports headless mode execution.
        enabled (bool): True if definition is active.
        metadata (Dict[str, Any]): Additional browser metadata.
    """

    name: str
    browser_type: str
    aliases: List[str] = field(default_factory=list)
    platform: str = "windows"
    requires_confirmation: bool = False
    supports_headless: bool = True
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """
        Validate and normalize browser definition fields.
        """
        if not self.name or not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("BrowserDefinition requires a non-empty string 'name'.")

        if not self.browser_type or not isinstance(self.browser_type, str) or not self.browser_type.strip():
            raise ValueError("BrowserDefinition requires a non-empty string 'browser_type'.")

        self.name = self.name.strip()
        self.browser_type = self.browser_type.strip().lower()
        self.platform = str(self.platform).lower().strip()

        # Normalize aliases
        normalized_aliases: List[str] = []
        canonical_lower = self.name.lower()
        if canonical_lower not in normalized_aliases:
            normalized_aliases.append(canonical_lower)

        for alias in self.aliases:
            if isinstance(alias, str) and alias.strip():
                clean_alias = alias.strip().lower()
                if clean_alias not in normalized_aliases:
                    normalized_aliases.append(clean_alias)

        self.aliases = normalized_aliases

    def matches(self, query: str) -> bool:
        """
        Checks whether a search query or alias matches this browser.
        """
        if not query or not isinstance(query, str):
            return False
        clean_query = query.strip().lower()
        if clean_query == self.name.lower():
            return True
        return clean_query in self.aliases

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts BrowserDefinition to a JSON-serializable dictionary.
        """
        return {
            "name": self.name,
            "browser_type": self.browser_type,
            "aliases": list(self.aliases),
            "platform": self.platform,
            "requires_confirmation": self.requires_confirmation,
            "supports_headless": self.supports_headless,
            "enabled": self.enabled,
            "metadata": dict(self.metadata),
        }
