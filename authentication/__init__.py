"""
Authentication package initializer for Part 17 — Multi-User Authentication & Authorization.
"""

from authentication.user_role import UserRole
from authentication.user import User
from authentication.authentication_state import AuthenticationState
from authentication.authentication_result import AuthenticationResult
from authentication.identity_provider import IdentityProvider, InMemoryIdentityProvider
from authentication.authentication_manager import AuthenticationManager
from authentication.authorization_manager import AuthorizationManager

__all__ = [
    "UserRole",
    "User",
    "AuthenticationState",
    "AuthenticationResult",
    "IdentityProvider",
    "InMemoryIdentityProvider",
    "AuthenticationManager",
    "AuthorizationManager",
]
