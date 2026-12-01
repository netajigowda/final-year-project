"""
AuditStore Module for Part 24 — Security Audit Logging & Event Monitoring.
Implements append-only, thread-safe local file storage (JSON Lines) with SHA-256 chain integrity verification.
PURE STORE ENGINE ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import json
import logging
import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from audit.audit_event import AuditEvent

logger = logging.getLogger("MultimodalControl")

GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"


class AuditStore:
    """
    Append-only local file storage manager for AuditEvents.
    Uses JSON Lines format with cryptographic SHA-256 hash chaining.
    """

    def __init__(self, log_file_path: Optional[Union[str, Path]] = None):
        if log_file_path:
            self.file_path = Path(log_file_path).resolve()
        else:
            self.file_path = Path("logs/audit.jsonl").resolve()

        self._lock = threading.Lock()
        self._ensure_directory()

        # Initialize last hash from file or GENESIS
        self.last_hash: str = self._load_last_hash()

    def _ensure_directory(self) -> None:
        """
        Creates parent directory if it does not exist.
        """
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            logger.error(f"AuditStore could not create directory '{self.file_path.parent}': {e}")

    def _load_last_hash(self) -> str:
        """
        Reads the last event from file to initialize hash chain.
        """
        if not self.file_path.exists():
            return GENESIS_HASH

        last_hash = GENESIS_HASH
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line_str = line.strip()
                    if not line_str:
                        continue
                    try:
                        data = json.loads(line_str)
                        if isinstance(data, dict) and "hash" in data:
                            last_hash = str(data["hash"])
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            logger.error(f"AuditStore error reading last hash from '{self.file_path}': {e}")

        return last_hash

    def append_event(self, event: AuditEvent) -> Tuple[bool, AuditEvent]:
        """
        Appends an event to the log file with correct hash chain link.
        Thread-safe and fail-safe against file write crashes.
        """
        with self._lock:
            try:
                # Link hash chain
                event.prev_hash = self.last_hash
                event.hash = event.compute_hash(self.last_hash)

                line = json.dumps(event.to_dict(), ensure_ascii=False) + "\n"
                with open(self.file_path, "a", encoding="utf-8") as f:
                    f.write(line)
                    f.flush()

                self.last_hash = event.hash
                return True, event
            except Exception as e:
                logger.error(f"AuditStore append failure for event '{event.event_id}': {e}")
                return False, event

    def read_all_events(self) -> List[AuditEvent]:
        """
        Reads all events in chronological order. Safe against malformed lines.
        """
        events: List[AuditEvent] = []
        if not self.file_path.exists():
            return events

        with self._lock:
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line_str = line.strip()
                        if not line_str:
                            continue
                        try:
                            data = json.loads(line_str)
                            if isinstance(data, dict):
                                evt = AuditEvent.from_dict(data)
                                events.append(evt)
                        except (json.JSONDecodeError, Exception) as parse_err:
                            logger.warning(f"AuditStore skipped malformed audit line: {parse_err}")
            except Exception as e:
                logger.error(f"AuditStore error reading events from '{self.file_path}': {e}")

        return events

    def verify_chain_integrity(self) -> Tuple[bool, int, Optional[str]]:
        """
        Verifies SHA-256 chain integrity across all stored audit events.
        Returns (is_valid: bool, total_events: int, tampered_event_id: Optional[str])
        """
        events = self.read_all_events()
        if not events:
            return True, 0, None

        expected_prev_hash = GENESIS_HASH
        for idx, evt in enumerate(events):
            if evt.prev_hash != expected_prev_hash:
                logger.warning(f"AuditStore TAMPER DETECTED at step {idx} ({evt.event_id}): prev_hash '{evt.prev_hash}' != expected '{expected_prev_hash}'.")
                return False, len(events), evt.event_id

            if not evt.verify_integrity(expected_prev_hash):
                logger.warning(f"AuditStore TAMPER DETECTED at step {idx} ({evt.event_id}): Hash payload mismatch.")
                return False, len(events), evt.event_id

            expected_prev_hash = evt.hash

        return True, len(events), None
