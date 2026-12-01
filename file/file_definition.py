"""
FileDefinition Model for Part 22 — JARVIS Controlled File, Folder & Download Automation.
Encapsulates structured data representing a requested filesystem or download action.
PURE DATA MODEL ONLY — NO DIRECT UNRESTRICTED OS COMMAND EXECUTION OR SUBPROCESS IMPORTS.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

SUPPORTED_FILE_OPERATIONS = {
    "DOWNLOAD",
    "UPLOAD",
    "OPEN_FILE",
    "FIND_FILE",
    "CREATE_FILE",
    "CREATE_FOLDER",
    "RENAME_FILE",
    "MOVE_FILE",
    "COPY_FILE",
    "DELETE_FILE",
    "DELETE_FOLDER",
}


@dataclass
class FileDefinition:
    """
    Structured model defining a requested file, folder, or download operation.

    Attributes:
        operation (str): Canonical operation name.
        source (Optional[str]): Source file/folder path or identifier.
        destination (Optional[str]): Destination path or folder.
        file_name (Optional[str]): Target file name.
        folder_name (Optional[str]): Target folder name.
        url (Optional[str]): Source download URL.
        content (Optional[str]): Safe text content for file creation.
        overwrite (bool): True to permit overwriting existing target.
        metadata (Dict[str, Any]): Additional operation metadata.
    """

    operation: str
    source: Optional[str] = None
    destination: Optional[str] = None
    file_name: Optional[str] = None
    folder_name: Optional[str] = None
    url: Optional[str] = None
    content: Optional[str] = None
    overwrite: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """
        Validate and normalize FileDefinition attributes.
        """
        if not self.operation or not isinstance(self.operation, str) or not self.operation.strip():
            raise ValueError("FileDefinition requires a non-empty string 'operation'.")

        self.operation = self.operation.strip().upper()
        if self.operation not in SUPPORTED_FILE_OPERATIONS:
            raise ValueError(f"Unsupported file operation '{self.operation}'.")

        if self.source:
            self.source = self.source.strip()
        if self.destination:
            self.destination = self.destination.strip()
        if self.file_name:
            self.file_name = self.file_name.strip()
        if self.folder_name:
            self.folder_name = self.folder_name.strip()
        if self.url:
            self.url = self.url.strip()

    def to_dict(self) -> Dict[str, Any]:
        """
        Converts FileDefinition to a JSON-serializable dictionary.
        """
        return {
            "operation": self.operation,
            "source": self.source,
            "destination": self.destination,
            "file_name": self.file_name,
            "folder_name": self.folder_name,
            "url": self.url,
            "content": self.content,
            "overwrite": self.overwrite,
            "metadata": dict(self.metadata),
        }
