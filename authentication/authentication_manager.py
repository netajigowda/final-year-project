"""
AuthenticationManager for Part 17 — Multi-User Authentication & Authorization.
Manages user accounts, session state transitions, confidence thresholds, and fail-closed security.
PURE MANAGEMENT MODEL ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import time
from typing import Any, Dict, List, Optional, Tuple
from authentication.authentication_result import AuthenticationResult
from authentication.authentication_state import AuthenticationState
from authentication.identity_provider import IdentityProvider, InMemoryIdentityProvider
from authentication.user import User
from authentication.user_role import UserRole

logger = logging.getLogger("MultimodalControl")


class AuthenticationManager:
    """
    Core authentication manager enforcing multi-user registration, identity verification,
    role-based user management, and fail-closed session security.
    """

    def __init__(
        self,
        identity_provider: Optional[IdentityProvider] = None,
        min_confidence: float = 0.70,
        session_timeout_seconds: Optional[float] = None,
    ):
        self.identity_provider: IdentityProvider = identity_provider or InMemoryIdentityProvider()
        self.min_confidence: float = min_confidence
        self.session_timeout_seconds: Optional[float] = session_timeout_seconds

        self._users: Dict[str, User] = {}
        self._owner_id: Optional[str] = None

        self._state: AuthenticationState = AuthenticationState.LOCKED
        self._current_user: Optional[User] = None
        self._last_auth_time: Optional[float] = None

    @property
    def state(self) -> AuthenticationState:
        # Check session expiry if configured
        if self._state == AuthenticationState.AUTHENTICATED and self.session_timeout_seconds and self._last_auth_time:
            if time.time() - self._last_auth_time > self.session_timeout_seconds:
                self._state = AuthenticationState.EXPIRED
                self._current_user = None
        return self._state

    def register_owner(self, user_id: str, display_name: str, identity_data: Optional[Dict[str, Any]] = None) -> Tuple[bool, str]:
        """
        Registers the initial system Owner. Allowed if no owner exists yet or called by existing owner.
        """
        if not user_id or not str(user_id).strip():
            return False, "User ID cannot be empty."

        if self._owner_id is not None and self._owner_id != user_id:
            # Requires existing owner authorization
            if not self.is_authenticated() or not self._current_user or not self._current_user.role.is_owner:
                return False, "Only an active authenticated Owner can transfer or register a new Owner."

        user = User(user_id=user_id, display_name=display_name, role=UserRole.OWNER, is_active=True)
        self._users[user_id] = user
        self._owner_id = user_id

        if identity_data and self.identity_provider:
            self.identity_provider.register_identity(user_id, identity_data)

        logger.info(f"Registered Owner: {display_name} ({user_id})")
        return True, "Owner registered successfully."

    def register_user(
        self,
        user_id: str,
        display_name: str,
        role: UserRole = UserRole.AUTHORIZED_USER,
        identity_data: Optional[Dict[str, Any]] = None,
        requestor_user_id: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """
        Registers a new user (AUTHORIZED_USER or GUEST).
        Only the authenticated OWNER is allowed to register new users.
        """
        if not user_id or not str(user_id).strip():
            return False, "User ID cannot be empty."

        # Permission check: Requestor must be authenticated OWNER
        requestor = self._get_requestor(requestor_user_id)
        if not requestor or not requestor.role.is_owner:
            return False, "User registration rejected: Only an authenticated OWNER can register users."

        if role == UserRole.OWNER and self._owner_id is not None and self._owner_id != user_id:
            return False, "Use register_owner() to manage system ownership."

        user = User(user_id=user_id, display_name=display_name, role=role, is_active=True)
        self._users[user_id] = user

        if identity_data and self.identity_provider:
            self.identity_provider.register_identity(user_id, identity_data)

        logger.info(f"Registered User '{display_name}' ({user_id}) with role {role}")
        return True, f"User '{display_name}' registered successfully."

    def disable_user(self, user_id: str, requestor_user_id: Optional[str] = None) -> Tuple[bool, str]:
        """
        Disables a user account. Only the authenticated OWNER can disable users.
        """
        requestor = self._get_requestor(requestor_user_id)
        if not requestor or not requestor.role.is_owner:
            return False, "Only an authenticated OWNER can disable users."

        if user_id not in self._users:
            return False, f"User '{user_id}' not found."

        if user_id == self._owner_id:
            return False, "Cannot disable the system Owner account."

        self._users[user_id].is_active = False
        if self._current_user and self._current_user.user_id == user_id:
            self.logout()

        return True, f"User '{user_id}' disabled successfully."

    def remove_user(self, user_id: str, requestor_user_id: Optional[str] = None) -> Tuple[bool, str]:
        """
        Removes a user account. Only the authenticated OWNER can remove users.
        """
        requestor = self._get_requestor(requestor_user_id)
        if not requestor or not requestor.role.is_owner:
            return False, "Only an authenticated OWNER can remove users."

        if user_id not in self._users:
            return False, f"User '{user_id}' not found."

        if user_id == self._owner_id:
            return False, "Cannot remove the system Owner account."

        del self._users[user_id]
        if self.identity_provider:
            self.identity_provider.remove_identity(user_id)

        if self._current_user and self._current_user.user_id == user_id:
            self.logout()

        return True, f"User '{user_id}' removed successfully."

    def get_user(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)

    def list_users(self) -> List[User]:
        return list(self._users.values())

    def authenticate(self, identity_input: Dict[str, Any]) -> AuthenticationResult:
        """
        Verifies identity input, checks account status and confidence score,
        and transitions session state.
        Fails closed on any verification error or unauthorized identity.
        """
        self._state = AuthenticationState.AUTHENTICATING

        try:
            if not identity_input:
                return self._fail_auth(AuthenticationState.REJECTED, "Empty identity verification input.")

            success, uid, confidence, reason = self.identity_provider.verify_identity(identity_input)

            if not success or not uid:
                return self._fail_auth(AuthenticationState.REJECTED, f"Identity verification failed: {reason}")

            if confidence < self.min_confidence:
                return self._fail_auth(
                    AuthenticationState.REJECTED,
                    f"Identity confidence {confidence:.2f} below required threshold {self.min_confidence:.2f}."
                )

            user = self.get_user(uid)
            if not user:
                return self._fail_auth(AuthenticationState.REJECTED, f"User '{uid}' is not registered in system.")

            if not user.is_active:
                return self._fail_auth(AuthenticationState.REJECTED, f"User '{user.display_name}' account is disabled.")

            if user.role.is_unknown:
                return self._fail_auth(AuthenticationState.REJECTED, f"User '{user.display_name}' has UNKNOWN role.")

            # Authentication Success
            self._state = AuthenticationState.AUTHENTICATED
            self._current_user = user
            self._last_auth_time = time.time()

            logger.info(f"Authentication SUCCESS: User '{user.display_name}' ({user.user_id}) | Role={user.role}")

            return AuthenticationResult(
                success=True,
                state=AuthenticationState.AUTHENTICATED.value,
                user_id=user.user_id,
                display_name=user.display_name,
                role=str(user.role),
                confidence=confidence,
                reason="Authentication successful.",
                timestamp=self._last_auth_time
            )

        except Exception as e:
            logger.error(f"Authentication exception occurred: {str(e)}")
            return self._fail_auth(AuthenticationState.ERROR, f"Authentication system error: {str(e)}")

    def lock(self) -> None:
        """
        Locks authentication session.
        """
        self._state = AuthenticationState.LOCKED
        self._current_user = None

    def unlock(self, user_id: Optional[str] = None) -> Tuple[bool, str]:
        """
        Unlocks session if a valid user is provided or active session exists.
        """
        if user_id:
            user = self.get_user(user_id)
            if user and user.is_active and not user.role.is_unknown:
                self._state = AuthenticationState.AUTHENTICATED
                self._current_user = user
                self._last_auth_time = time.time()
                return True, f"Unlocked for user '{user.display_name}'."
            return False, "Unlock failed: Invalid or inactive user."

        if self._current_user and self._current_user.is_active:
            self._state = AuthenticationState.AUTHENTICATED
            self._last_auth_time = time.time()
            return True, f"Unlocked for active user '{self._current_user.display_name}'."

        return False, "Unlock failed: No authenticated user active."

    def logout(self) -> None:
        """
        Logs out current user and locks session.
        """
        self._state = AuthenticationState.LOCKED
        self._current_user = None
        self._last_auth_time = None

    def is_authenticated(self) -> bool:
        """
        Returns True ONLY if session state is AUTHENTICATED and current_user is active.
        """
        return (
            self.state == AuthenticationState.AUTHENTICATED
            and self._current_user is not None
            and self._current_user.is_active
            and not self._current_user.role.is_unknown
        )


    def get_current_user(self) -> Optional[User]:
        if self.is_authenticated():
            return self._current_user
        return None

    def _fail_auth(self, target_state: AuthenticationState, reason: str) -> AuthenticationResult:
        """
        Helper method to fail-closed on any authentication rejection or error.
        """
        self._state = target_state
        self._current_user = None
        self._last_auth_time = None

        logger.warning(f"Authentication FAILED closed: {reason} | State={target_state}")

        return AuthenticationResult(
            success=False,
            state=target_state.value,
            user_id=None,
            display_name=None,
            role=UserRole.UNKNOWN.value,
            confidence=0.0,
            reason=reason,
            timestamp=time.time()
        )

    def _get_requestor(self, requestor_user_id: Optional[str]) -> Optional[User]:
        if requestor_user_id:
            return self.get_user(requestor_user_id)
        return self._current_user
