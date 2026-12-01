"""
IdentityVerifier Engine for Part 25 — Real User Identity Verification.
Evaluates camera visual input against registered identity templates with strict confidence thresholds
and real temporal liveness verification.
PURE VERIFICATION ENGINE ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import logging
import time
from typing import Any, Dict, Optional

from authentication.user_role import UserRole
from identity.identity_definition import IdentityState, LivenessState
from identity.identity_provider import BaseIdentityProvider
from identity.identity_result import IdentityResult
from identity.liveness_detector import LivenessDetector

logger = logging.getLogger("MultimodalControl")


class IdentityVerifier:
    """
    Deterministic identity verifier enforcing confidence thresholds, anti-spoofing liveness checks,
    and fail-closed security.
    """

    def __init__(
        self,
        provider: BaseIdentityProvider,
        min_confidence: float = 0.70,
        verification_timeout_seconds: float = 5.0,
        require_liveness: bool = False,
        liveness_detector: Optional[LivenessDetector] = None,
    ):
        self.provider: BaseIdentityProvider = provider
        self.min_confidence: float = min_confidence
        self.verification_timeout_seconds: float = verification_timeout_seconds
        self.require_liveness: bool = require_liveness
        self.liveness_detector: LivenessDetector = liveness_detector or LivenessDetector(enabled=require_liveness)

    def verify_identity(self, visual_input: Any, min_confidence_override: Optional[float] = None) -> IdentityResult:
        """
        Verifies visual input against registered identities.
        Returns structured IdentityResult.
        Fails closed on missing input, low confidence, provider error, liveness failure, or exception.
        """
        threshold = min_confidence_override if min_confidence_override is not None else self.min_confidence

        if visual_input is None:
            logger.warning("Identity verification REJECTED: visual_input is None.")
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="Identity verification rejected: visual input is None.",
                error="MISSING_INPUT"
            )

        try:
            start_time = time.time()

            # Execute provider verification
            res: IdentityResult = self.provider.verify(visual_input, min_confidence=threshold)

            elapsed = time.time() - start_time
            if elapsed > self.verification_timeout_seconds:
                logger.warning(f"Identity verification TIMEOUT ({elapsed:.2f}s > {self.verification_timeout_seconds}s).")
                return IdentityResult(
                    success=False,
                    state=IdentityState.EXPIRED.value,
                    role=UserRole.UNKNOWN.value,
                    confidence=0.0,
                    message="Identity verification timed out.",
                    error="VERIFICATION_TIMEOUT"
                )

            # Evaluate Liveness Detection if configured
            if self.require_liveness:
                l_state, l_score, l_msg = self.liveness_detector.evaluate_liveness(visual_input)
                res.liveness_state = str(l_state)

                if l_state == LivenessState.FAILED:
                    logger.warning(f"Identity verification REJECTED: Anti-spoofing liveness failed ({l_msg}).")
                    return IdentityResult(
                        success=False,
                        state=IdentityState.REJECTED.value,
                        user_id=res.user_id,
                        display_name=res.display_name,
                        role=UserRole.UNKNOWN.value,
                        confidence=res.confidence,
                        liveness_state=LivenessState.FAILED.value,
                        message=f"Liveness verification failed: {l_msg}",
                        error="LIVENESS_FAILED"
                    )

            if not res.success or res.state != IdentityState.VERIFIED.value:
                logger.warning(f"Identity verification FAILED: state={res.state}, message='{res.message}'.")
                return IdentityResult(
                    success=False,
                    state=res.state or IdentityState.REJECTED.value,
                    user_id=res.user_id,
                    display_name=res.display_name,
                    role=UserRole.UNKNOWN.value,
                    confidence=res.confidence,
                    liveness_state=res.liveness_state,
                    message=res.message or "Identity verification failed.",
                    error=res.error or "VERIFICATION_FAILED"
                )

            # Strict Confidence Threshold Check
            if res.confidence < threshold:
                logger.warning(f"Identity verification REJECTED: Confidence {res.confidence:.2f} < threshold {threshold:.2f}.")
                return IdentityResult(
                    success=False,
                    state=IdentityState.LOW_CONFIDENCE.value,
                    user_id=res.user_id,
                    display_name=res.display_name,
                    role=UserRole.UNKNOWN.value,
                    confidence=res.confidence,
                    liveness_state=res.liveness_state,
                    message=f"Identity confidence {res.confidence:.2f} below required threshold {threshold:.2f}.",
                    error="LOW_CONFIDENCE"
                )

            logger.info(f"Identity VERIFIED: '{res.display_name}' ({res.user_id}) | Role={res.role} | Confidence={res.confidence:.2f}")
            return res

        except Exception as e:
            logger.error(f"IdentityVerifier exception occurred: {str(e)}")
            return IdentityResult(
                success=False,
                state=IdentityState.ERROR.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message=f"Identity verification error: {str(e)}",
                error=f"VERIFICATION_EXCEPTION: {str(e)}"
            )
