"""
Identity Package for Part 25 — Real-Time Continuous Identity & Liveness Verification.
Provides real identity registration, verification, enrollment, liveness detection,
continuous background monitoring, walk-away protection, user switching, and security binding
to Part 17 Authentication & Authorization architecture.
"""

from identity.continuous_monitor import ContinuousIdentityMonitor
from identity.identity_definition import IdentityState, LivenessState
from identity.identity_enrollment import IdentityEnrollmentManager
from identity.identity_manager import IdentityManager
from identity.identity_provider import BaseIdentityProvider, MockIdentityProvider, RealIdentityProvider
from identity.identity_record import IdentityRecord
from identity.identity_result import IdentityResult
from identity.identity_session import IdentitySession
from identity.identity_verifier import IdentityVerifier
from identity.liveness_detector import LivenessDetector

__all__ = [
    "IdentityState",
    "LivenessState",
    "IdentityRecord",
    "IdentityResult",
    "BaseIdentityProvider",
    "MockIdentityProvider",
    "RealIdentityProvider",
    "IdentityEnrollmentManager",
    "IdentityVerifier",
    "LivenessDetector",
    "ContinuousIdentityMonitor",
    "IdentitySession",
    "IdentityManager",
]
