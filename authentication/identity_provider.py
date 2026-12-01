"""
IdentityProvider Interface & In-Memory Stub for Part 17 — Multi-User Authentication.
Abstract boundary for biometric (face, voice, passcode) verification providers.
PURE DECISION MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple


class IdentityProvider(ABC):
    """
    Abstract interface for biometric and identity verification providers.
    """

    @abstractmethod
    def register_identity(self, user_id: str, identity_data: Dict[str, Any]) -> bool:
        """
        Registers identity feature template or verification key for user.
        """
        pass

    @abstractmethod
    def verify_identity(self, identity_input: Dict[str, Any]) -> Tuple[bool, Optional[str], float, str]:
        """
        Verifies identity input against stored registered templates.
        Returns: (success: bool, user_id: Optional[str], confidence: float, reason: str)
        """
        pass

    @abstractmethod
    def remove_identity(self, user_id: str) -> bool:
        """
        Removes identity templates for user_id.
        """
        pass


class InMemoryIdentityProvider(IdentityProvider):
    """
    In-Memory IdentityProvider implementation for deterministic testing and modular extension.
    Supports key token, face encoding stub, voice print stub, or passcode matching.
    """

    def __init__(self):
        # user_id -> dict of identity tokens / features
        self._identities: Dict[str, Dict[str, Any]] = {}

    def register_identity(self, user_id: str, identity_data: Dict[str, Any]) -> bool:
        if not user_id:
            return False
        self._identities[user_id] = dict(identity_data or {})
        return True

    def verify_identity(self, identity_input: Dict[str, Any]) -> Tuple[bool, Optional[str], float, str]:
        if not identity_input:
            return False, None, 0.0, "Empty identity input provided."

        target_user_id = identity_input.get("user_id")
        token = identity_input.get("token") or identity_input.get("passcode") or identity_input.get("face_token")

        if target_user_id:
            if target_user_id not in self._identities:
                return False, None, 0.0, f"User '{target_user_id}' identity features not registered."

            user_features = self._identities[target_user_id]
            stored_token = user_features.get("token") or user_features.get("passcode") or user_features.get("face_token")

            if token and stored_token and token == stored_token:
                confidence = float(identity_input.get("simulated_confidence", 0.95))
                return True, target_user_id, confidence, "Identity verified successfully."
            else:
                return False, target_user_id, 0.2, "Identity feature verification mismatch."

        # Search all registered users for matching token
        if token:
            for uid, features in self._identities.items():
                st = features.get("token") or features.get("passcode") or features.get("face_token")
                if st == token:
                    confidence = float(identity_input.get("simulated_confidence", 0.95))
                    return True, uid, confidence, "Match found for identity token."

        return False, None, 0.0, "No matching registered identity found."

    def remove_identity(self, user_id: str) -> bool:
        if user_id in self._identities:
            del self._identities[user_id]
            return True
        return False
