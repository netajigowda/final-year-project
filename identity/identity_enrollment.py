"""
IdentityEnrollmentManager for Part 24 — Real User Identity Verification.
Enforces owner-only enrollment workflows and role escalation security boundaries.
PURE ENROLLMENT LOGIC ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import time
from typing import Any, Dict, Optional, Tuple

from authentication.user import User
from authentication.user_role import UserRole
from identity.identity_definition import IdentityState
from identity.identity_provider import BaseIdentityProvider
from identity.identity_record import IdentityRecord

logger = logging.getLogger("MultimodalControl")


class IdentityEnrollmentManager:
    """
    Manages identity enrollment, update, and removal workflows.
    Enforces strict role assignment security and privilege escalation prevention.
    """

    def __init__(self, provider: BaseIdentityProvider):
        self.provider: BaseIdentityProvider = provider

    def enroll_identity(
        self,
        requestor: Optional[User],
        new_user_id: str,
        display_name: str,
        target_role: UserRole = UserRole.AUTHORIZED_USER,
        template_input: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str, Optional[IdentityRecord]]:
        """
        Enrolls a new user identity or updates an existing identity.
        STRICT SECURITY RULE:
        - Only an authenticated OWNER user can enroll users.
        - GUEST, AUTHORIZED_USER, and UNKNOWN users CANNOT enroll users or escalate permissions.
        - Voice/text commands cannot escalate roles.
        """
        if not new_user_id or not str(new_user_id).strip():
            return False, "Enrollment failed: User ID cannot be empty.", None

        if not display_name or not str(display_name).strip():
            return False, "Enrollment failed: Display name cannot be empty.", None

        # STAGE 1 — Requestor Authentication & Owner Role Validation
        if requestor is None:
            logger.warning(f"Enrollment REJECTED for '{new_user_id}': Requestor is None (unauthenticated).")
            return False, "Enrollment REJECTED: Requestor is unauthenticated.", None

        if not requestor.is_active:
            logger.warning(f"Enrollment REJECTED for '{new_user_id}': Requestor '{requestor.display_name}' account is inactive.")
            return False, f"Enrollment REJECTED: Requestor '{requestor.display_name}' account is inactive.", None

        if not requestor.role.is_owner:
            logger.warning(f"Enrollment REJECTED for '{new_user_id}': Requestor '{requestor.display_name}' role '{requestor.role}' is not OWNER.")
            return False, f"Enrollment REJECTED: Only an authenticated OWNER can enroll new user identities (requestor role: {requestor.role}).", None

        # STAGE 2 — Role Assignment Security & Privilege Escalation Checks
        if target_role == UserRole.UNKNOWN:
            return False, "Enrollment REJECTED: Cannot enroll identity with UNKNOWN role.", None

        # Prevent assigning OWNER role to new users via standard enrollment unless explicitly permitted
        if target_role == UserRole.OWNER and new_user_id != requestor.user_id:
            # Check if an owner already exists in provider
            existing_records = self.provider.list_records()
            has_owner = any(r.role == UserRole.OWNER for r in existing_records)
            if has_owner:
                logger.warning(f"Enrollment REJECTED: Privilege escalation blocked. Cannot register additional OWNER '{new_user_id}'.")
                return False, "Enrollment REJECTED: System already has an assigned OWNER. Additional OWNER accounts are blocked.", None

        # STAGE 3 — Identity Record Construction & Persistence
        now = time.time()
        record = IdentityRecord(
            user_id=new_user_id,
            display_name=display_name,
            role=target_role,
            enabled=True,
            created_at=now,
            updated_at=now,
            verification_enabled=True,
            template_hash=f"hash_{new_user_id}_{int(now)}",
            metadata=metadata or {},
        )

        ok = self.provider.register_record(record, template_input=template_input)
        if not ok:
            return False, f"Enrollment failed: Provider could not store identity for '{new_user_id}'.", None

        logger.info(f"Identity ENROLLED successfully: '{display_name}' ({new_user_id}) | Role={target_role} | Requestor={requestor.display_name}")
        return True, f"Identity '{display_name}' enrolled successfully with role {target_role}.", record

    def disable_identity(self, requestor: Optional[User], target_user_id: str) -> Tuple[bool, str]:
        """
        Disables an enrolled user identity.
        Only an authenticated OWNER can disable identities.
        """
        if requestor is None or not requestor.role.is_owner:
            return False, "Disabling identity REJECTED: Only an authenticated OWNER can disable user identities."

        record = self.provider.get_record(target_user_id)
        if not record:
            return False, f"Identity record '{target_user_id}' not found."

        if record.role == UserRole.OWNER and record.user_id == requestor.user_id:
            return False, "Cannot disable the primary OWNER identity record."

        record.enabled = False
        record.updated_at = time.time()
        self.provider.register_record(record)
        logger.info(f"Disabled identity record for '{target_user_id}'.")
        return True, f"Identity record '{target_user_id}' disabled successfully."

    def remove_identity(self, requestor: Optional[User], target_user_id: str) -> Tuple[bool, str]:
        """
        Removes an enrolled user identity.
        Only an authenticated OWNER can remove identities.
        """
        if requestor is None or not requestor.role.is_owner:
            return False, "Removing identity REJECTED: Only an authenticated OWNER can remove user identities."

        record = self.provider.get_record(target_user_id)
        if not record:
            return False, f"Identity record '{target_user_id}' not found."

        if record.role == UserRole.OWNER and record.user_id == requestor.user_id:
            return False, "Cannot remove the primary OWNER identity record."

        ok = self.provider.remove_record(target_user_id)
        if not ok:
            return False, f"Could not remove identity record '{target_user_id}'."

        logger.info(f"Removed identity record for '{target_user_id}'.")
        return True, f"Identity record '{target_user_id}' removed successfully."
