"""
ApplicationDefinition Model for Part 20 — JARVIS Application Control.
Encapsulates controlled metadata, launch/close identifiers, and alias definitions for approved desktop applications.
PURE DATA MODEL ONLY — NO DIRECT UNRESTRICTED OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class ApplicationDefinition:
    """
    Structured model defining an approved desktop application for JARVIS control.

    Attributes:
        name (str): Canonical display name (e.g., "Chrome", "VS Code").
        launch_identifier (str): Trusted, approved launch identifier/executable name.
        close_identifier (str): Trusted process name for closing application.
        aliases (List[str]): List of lowercased alias phrases.
        platform (str): Operating system platform ("windows").
        requires_confirmation (bool): True if launching requires confirmation.
        enabled (bool): True if definition is active.
        metadata (Dict[str, Any]): Additional application metadata.
    """

    name: str
    launch_identifier: str
    close_identifier: str
    aliases: List[str] = field(default_factory=list)
    platform: str = "windows"
    requires_confirmation: bool = False
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """
        Validate and normalize application definition fields.
        """
        if not self.name or not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("ApplicationDefinition requires a non-empty string 'name'.")

        if not self.launch_identifier or not isinstance(self.launch_identifier, str) or not self.launch_identifier.strip():
            raise ValueError("ApplicationDefinition requires a non-empty string 'launch_identifier'.")

        if not self.close_identifier or not isinstance(self.close_identifier, str) or not self.close_identifier.strip():
            raise ValueError("ApplicationDefinition requires a non-empty string 'close_identifier'.")

        self.name = self.name.strip()
        self.launch_identifier = self.launch_identifier.strip()
        self.close_identifier = self.close_identifier.strip()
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
        Checks whether a search query or alias matches this application.
        """
        if not query or not isinstance(query, str):
            return False
        clean_query = query.strip().lower()
        if clean_query == self.name.lower():
            return True
        return clean_query in self.aliases

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts ApplicationDefinition to a JSON-serializable dictionary.
        """
        return {
            "name": self.name,
            "launch_identifier": self.launch_identifier,
            "close_identifier": self.close_identifier,
            "aliases": list(self.aliases),
            "platform": self.platform,
            "requires_confirmation": self.requires_confirmation,
            "enabled": self.enabled,
            "metadata": dict(self.metadata),
        }
