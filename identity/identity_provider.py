"""
IdentityProvider Abstraction & Implementation for Part 25 — Real User Identity Verification.
Provides BaseIdentityProvider abstract class, MockIdentityProvider for software testing/demos,
and RealIdentityProvider for real local on-device computer-vision matching.
STRICT PRIVACY GUARANTEE: NO BIOMETRIC DATA SENT TO EXTERNAL CLOUD SERVICES.
PURE PROVIDER ENGINE ONLY — NO DIRECT OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import hashlib
import logging
import os
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np

from authentication.user_role import UserRole
from identity.identity_definition import IdentityState, LivenessState
from identity.identity_record import IdentityRecord
from identity.identity_result import IdentityResult

logger = logging.getLogger("MultimodalControl")


class BaseIdentityProvider(ABC):
    """
    Abstract Base Class defining the identity provider contract.
    """

    @abstractmethod
    def register_record(self, record: IdentityRecord, template_input: Optional[Any] = None) -> bool:
        """Registers or updates an identity record."""
        pass

    @abstractmethod
    def remove_record(self, user_id: str) -> bool:
        """Removes a registered identity record."""
        pass

    @abstractmethod
    def get_record(self, user_id: str) -> Optional[IdentityRecord]:
        """Retrieves identity record by user_id."""
        pass

    @abstractmethod
    def list_records(self) -> List[IdentityRecord]:
        """Lists all registered identity records."""
        pass

    @abstractmethod
    def verify(self, visual_input: Any, min_confidence: float = 0.70) -> IdentityResult:
        """Verifies visual input against registered identity templates."""
        pass


class MockIdentityProvider(BaseIdentityProvider):
    """
    Deterministic Mock Identity Provider for software-only unit testing and safe dry-run demos.
    Requires no physical camera, no real faces, and no external cloud API.
    """

    def __init__(self, records: Optional[List[IdentityRecord]] = None):
        self._records: Dict[str, IdentityRecord] = {}
        self._template_map: Dict[str, str] = {}  # face_id / mock_key -> user_id
        if records:
            for r in records:
                self.register_record(r)

    def register_record(self, record: IdentityRecord, template_input: Optional[Any] = None) -> bool:
        if not record or not record.user_id:
            return False
        record.updated_at = time.time()
        self._records[record.user_id] = record

        # Register mock face_id or template key if provided
        if template_input:
            if isinstance(template_input, str):
                self._template_map[template_input] = record.user_id
            elif isinstance(template_input, dict) and "face_id" in template_input:
                self._template_map[template_input["face_id"]] = record.user_id

        # Also map standard mock template aliases
        mock_key = record.metadata.get("mock_face_id") or record.user_id
        self._template_map[mock_key] = record.user_id

        logger.info(f"MockIdentityProvider registered identity record for '{record.display_name}' ({record.user_id}).")
        return True

    def remove_record(self, user_id: str) -> bool:
        if user_id in self._records:
            del self._records[user_id]
            # Clean up template map
            keys_to_del = [k for k, v in self._template_map.items() if v == user_id]
            for k in keys_to_del:
                del self._template_map[k]
            return True
        return False

    def get_record(self, user_id: str) -> Optional[IdentityRecord]:
        return self._records.get(user_id)

    def list_records(self) -> List[IdentityRecord]:
        return list(self._records.values())

    def verify(self, visual_input: Any, min_confidence: float = 0.70) -> IdentityResult:
        """
        Evaluates mock visual input.
        Input can be dict: {"face_id": "face_owner", "confidence": 0.92},
        a str user_id, or a numpy array with mock metadata.
        """
        if visual_input is None:
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="Visual input is None; identity verification rejected.",
                error="MISSING_INPUT"
            )

        # Handle multiple face rejection simulation in mock inputs
        if isinstance(visual_input, dict) and visual_input.get("multiple_faces", False):
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="Multiple faces detected in frame; identity verification rejected.",
                error="MULTIPLE_FACES_DETECTED"
            )

        mock_face_id = None
        confidence = 1.0

        if isinstance(visual_input, dict):
            mock_face_id = visual_input.get("face_id") or visual_input.get("user_id")
            confidence = float(visual_input.get("confidence", 1.0))
        elif isinstance(visual_input, str):
            mock_face_id = visual_input

        if not mock_face_id or mock_face_id not in self._template_map:
            return IdentityResult(
                success=False,
                state=IdentityState.UNKNOWN.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message=f"No identity match found for visual input '{mock_face_id}'.",
                error="UNKNOWN_IDENTITY"
            )

        matched_uid = self._template_map[mock_face_id]
        record = self.get_record(matched_uid)

        if not record:
            return IdentityResult(
                success=False,
                state=IdentityState.UNKNOWN.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message=f"Record for matched user '{matched_uid}' not found.",
                error="RECORD_NOT_FOUND"
            )

        if not record.enabled or not record.verification_enabled:
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                user_id=record.user_id,
                display_name=record.display_name,
                role=str(record.role),
                confidence=confidence,
                message=f"Identity record for '{record.display_name}' is disabled.",
                error="RECORD_DISABLED"
            )

        if confidence < min_confidence:
            return IdentityResult(
                success=False,
                state=IdentityState.LOW_CONFIDENCE.value,
                user_id=record.user_id,
                display_name=record.display_name,
                role=UserRole.UNKNOWN.value,
                confidence=confidence,
                message=f"Identity confidence {confidence:.2f} below required threshold {min_confidence:.2f}.",
                error="LOW_CONFIDENCE"
            )

        return IdentityResult(
            success=True,
            state=IdentityState.VERIFIED.value,
            user_id=record.user_id,
            display_name=record.display_name,
            role=str(record.role),
            confidence=confidence,
            liveness_state=LivenessState.SUPPORTED.value,
            message=f"Identity verified successfully for '{record.display_name}' ({record.role}).",
        )


class RealIdentityProvider(BaseIdentityProvider):
    """
    Local / On-Device Computer Vision Identity Provider for Part 25.
    Performs local face detection and lightweight feature descriptor matching using OpenCV.
    STRICT PRIVACY GUARANTEES:
    - Never calls external cloud APIs.
    - Does NOT store or persist raw webcam images/frames.
    - Stores only normalized mathematical descriptor summaries.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.enabled: bool = bool(self.config.get("real_identity_verification_enabled", True))
        self.multiple_faces_policy: str = self.config.get("multiple_faces_policy", "REJECT")
        self._records: Dict[str, IdentityRecord] = {}

        # Initialize OpenCV Face Detector
        self._face_cascade = None
        try:
            cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
            if os.path.exists(cascade_path):
                self._face_cascade = cv2.CascadeClassifier(cascade_path)
                logger.info(f"RealIdentityProvider loaded OpenCV face cascade from '{cascade_path}'.")
        except Exception as e:
            logger.warning(f"RealIdentityProvider could not load OpenCV face cascade: {str(e)}")

    def _extract_face_descriptor(self, face_patch: np.ndarray) -> np.ndarray:
        """
        Extracts a normalized spatial grid feature descriptor from a cropped face patch.
        Returns a 1D normalized float numpy array.
        """
        resized = cv2.resize(face_patch, (64, 64))
        if len(resized.shape) == 3:
            gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        else:
            gray = resized

        eq = cv2.equalizeHist(gray)
        vec = eq.astype(np.float32).flatten()
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm
        return vec

    def register_record(self, record: IdentityRecord, template_input: Optional[Any] = None) -> bool:
        if not record or not record.user_id:
            return False

        record.updated_at = time.time()

        if template_input is not None:
            if isinstance(template_input, np.ndarray):
                desc = self._extract_face_descriptor(template_input)
                record.template_data["descriptor"] = desc.tolist()
                record.template_hash = hashlib.sha256(desc.tobytes()).hexdigest()[:16]
            elif isinstance(template_input, dict) and "descriptor" in template_input:
                record.template_data["descriptor"] = template_input["descriptor"]
            elif isinstance(template_input, str):
                record.template_data["mock_key"] = template_input

        self._records[record.user_id] = record
        logger.info(f"RealIdentityProvider registered identity record for '{record.display_name}' ({record.user_id}).")
        return True

    def remove_record(self, user_id: str) -> bool:
        if user_id in self._records:
            del self._records[user_id]
            return True
        return False

    def get_record(self, user_id: str) -> Optional[IdentityRecord]:
        return self._records.get(user_id)

    def list_records(self) -> List[IdentityRecord]:
        return list(self._records.values())

    def verify(self, visual_input: Any, min_confidence: float = 0.70) -> IdentityResult:
        """
        Executes local CV face detection and descriptor verification.
        Supports both numpy image frames and mock simulation payloads.
        """
        if not self.enabled:
            return IdentityResult(
                success=False,
                state=IdentityState.ERROR.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="Real identity verification is disabled by configuration.",
                error="PROVIDER_DISABLED"
            )

        if visual_input is None:
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="Visual frame input is None.",
                error="MISSING_INPUT"
            )

        # Handle simulation/mock dictionary payloads for testing flexibility
        if isinstance(visual_input, dict):
            if visual_input.get("multiple_faces", False):
                return IdentityResult(
                    success=False,
                    state=IdentityState.REJECTED.value,
                    role=UserRole.UNKNOWN.value,
                    confidence=0.0,
                    message="Multiple faces detected in frame; verification rejected.",
                    error="MULTIPLE_FACES_DETECTED"
                )
            uid = visual_input.get("user_id") or visual_input.get("face_id")
            conf = float(visual_input.get("confidence", 1.0))

            rec = None
            if uid and uid in self._records:
                rec = self._records[uid]
            elif uid:
                for r in self._records.values():
                    if r.template_data.get("mock_key") == uid:
                        rec = r
                        break

            if rec:
                if conf < min_confidence:
                    return IdentityResult(
                        success=False,
                        state=IdentityState.LOW_CONFIDENCE.value,
                        user_id=rec.user_id,
                        display_name=rec.display_name,
                        role=UserRole.UNKNOWN.value,
                        confidence=conf,
                        message=f"Identity confidence {conf:.2f} < threshold {min_confidence:.2f}.",
                        error="LOW_CONFIDENCE"
                    )
                return IdentityResult(
                    success=True,
                    state=IdentityState.VERIFIED.value,
                    user_id=rec.user_id,
                    display_name=rec.display_name,
                    role=str(rec.role),
                    confidence=conf,
                    liveness_state=LivenessState.SUPPORTED.value,
                    message=f"Identity verified for '{rec.display_name}' ({rec.role}).",
                )
            elif uid:
                return IdentityResult(
                    success=False,
                    state=IdentityState.UNKNOWN.value,
                    role=UserRole.UNKNOWN.value,
                    confidence=0.0,
                    message=f"No identity record for face ID '{uid}'.",
                    error="UNKNOWN_IDENTITY"
                )

        # Handle string input fallback
        if isinstance(visual_input, str):
            rec = None
            if visual_input in self._records:
                rec = self._records[visual_input]
            else:
                for r in self._records.values():
                    if r.template_data.get("mock_key") == visual_input:
                        rec = r
                        break

            if rec:
                return IdentityResult(
                    success=True,
                    state=IdentityState.VERIFIED.value,
                    user_id=rec.user_id,
                    display_name=rec.display_name,
                    role=str(rec.role),
                    confidence=1.0,
                    liveness_state=LivenessState.SUPPORTED.value,
                    message=f"Identity verified for '{rec.display_name}'.",
                )
            return IdentityResult(
                success=False,
                state=IdentityState.UNKNOWN.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message=f"Unknown face key '{visual_input}'.",
                error="UNKNOWN_IDENTITY"
            )

        # Handle Real Numpy Camera Frame Processing
        if isinstance(visual_input, np.ndarray):
            return self._verify_numpy_frame(visual_input, min_confidence)

        return IdentityResult(
            success=False,
            state=IdentityState.REJECTED.value,
            role=UserRole.UNKNOWN.value,
            confidence=0.0,
            message="Unsupported visual input type.",
            error="INVALID_INPUT_TYPE"
        )

    def _verify_numpy_frame(self, frame: np.ndarray, min_confidence: float) -> IdentityResult:
        """
        Executes OpenCV face cascade detection and template matching on camera frame.
        """
        if frame.size == 0:
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="Visual frame is empty.",
                error="EMPTY_FRAME"
            )

        if self._face_cascade is None:
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="OpenCV face cascade detector is unavailable.",
                error="CV_MODEL_UNAVAILABLE"
            )

        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame

        faces = self._face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(40, 40)
        )

        if len(faces) == 0:
            return IdentityResult(
                success=False,
                state=IdentityState.UNKNOWN.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="No face detected in camera frame.",
                error="NO_FACE_DETECTED"
            )

        if len(faces) > 1:
            logger.warning(f"RealIdentityProvider detected {len(faces)} faces in frame. Policy '{self.multiple_faces_policy}' REJECTS.")
            return IdentityResult(
                success=False,
                state=IdentityState.REJECTED.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message=f"Multiple faces ({len(faces)}) detected in camera frame; verification rejected.",
                error="MULTIPLE_FACES_DETECTED"
            )

        x, y, w, h = faces[0]
        face_roi = frame[y:y+h, x:x+w]
        query_desc = self._extract_face_descriptor(face_roi)

        best_match_rec: Optional[IdentityRecord] = None
        best_similarity: float = 0.0

        for rec in self._records.values():
            if not rec.enabled or not rec.verification_enabled:
                continue

            stored_desc_list = rec.template_data.get("descriptor")
            if stored_desc_list and isinstance(stored_desc_list, list):
                stored_desc = np.array(stored_desc_list, dtype=np.float32)
                sim = float(np.dot(query_desc, stored_desc))
                if sim > best_similarity:
                    best_similarity = sim
                    best_match_rec = rec

        if not best_match_rec:
            return IdentityResult(
                success=False,
                state=IdentityState.UNKNOWN.value,
                role=UserRole.UNKNOWN.value,
                confidence=0.0,
                message="No matching registered face template found.",
                error="UNKNOWN_IDENTITY"
            )

        if best_similarity < min_confidence:
            return IdentityResult(
                success=False,
                state=IdentityState.LOW_CONFIDENCE.value,
                user_id=best_match_rec.user_id,
                display_name=best_match_rec.display_name,
                role=UserRole.UNKNOWN.value,
                confidence=best_similarity,
                message=f"Face similarity {best_similarity:.2f} below required threshold {min_confidence:.2f}.",
                error="LOW_CONFIDENCE"
            )

        return IdentityResult(
            success=True,
            state=IdentityState.VERIFIED.value,
            user_id=best_match_rec.user_id,
            display_name=best_match_rec.display_name,
            role=str(best_match_rec.role),
            confidence=best_similarity,
            liveness_state=LivenessState.SUPPORTED.value,
            message=f"Identity verified for '{best_match_rec.display_name}' ({best_match_rec.role}).",
        )
