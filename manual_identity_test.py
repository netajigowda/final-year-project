"""
Manual Hardware Test Script for Part 25 — Real Camera Identity & Liveness Verification.
Provides an opt-in live physical webcam testing interface.
No raw images or video frames are saved to disk.
Press 'Q' to quit.
"""

import sys
import time
import cv2

from identity.identity_manager import IdentityManager
from identity.identity_provider import RealIdentityProvider


def run_manual_hardware_test():
    print("=" * 80)
    print("                      REAL CAMERA IDENTITY TEST                         ")
    print("=" * 80)
    print("NOTICE: No raw images or video frames will be saved to disk.")
    print("Press 'Q' in the window to quit.\n")

    confirm = input("Do you want to start the live camera hardware test? (y/N): ").strip().lower()
    if confirm != "y":
        print("Manual hardware test cancelled.")
        return

    config = {
        "identity": {
            "enabled": True,
            "min_confidence": 0.70,
            "session_timeout_seconds": 300,
            "require_liveness": True,
            "real_identity_verification_enabled": True,
            "continuous_verification_interval_seconds": 0.5,
            "identity_loss_timeout_seconds": 2.0,
            "multiple_faces_policy": "REJECT",
        }
    }

    id_mgr = IdentityManager(config=config)

    # Prompt to enroll owner face frame from camera
    print("\nStarting camera (index 0)...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open webcam device index 0.")
        return

    print("\nPosition your face in front of the camera and press 'E' to enroll as System OWNER (Netaji).")
    print("Press 'Q' to quit.")

    enrolled = False

    while True:
        ret, frame = cap.read()
        if not ret or frame is None:
            print("ERROR: Failed to grab camera frame.")
            break

        display_frame = frame.copy()
        h, w = display_frame.shape[:2]

        if not enrolled:
            cv2.putText(display_frame, "Press 'E' to Enroll Owner | Press 'Q' to Quit", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        else:
            # Process frame continuous verification
            res = id_mgr.continuous_monitor.process_frame(frame)
            color = (0, 255, 0) if res.success else (0, 0, 255)
            status_str = f"User: {res.display_name or 'UNKNOWN'} | Role: {res.role} | Conf: {res.confidence:.2f}"
            liveness_str = f"Liveness: {res.liveness_state}"

            cv2.putText(display_frame, status_str, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            cv2.putText(display_frame, liveness_str, (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        cv2.imshow("JARVIS Part 25 — Real Camera Identity Test", display_frame)
        key = cv2.waitKey(30) & 0xFF

        if key == ord('q') or key == ord('Q'):
            break
        elif key == ord('e') or key == ord('E'):
            if not enrolled:
                ok, msg = id_mgr.register_owner("owner_netaji", "Netaji", template_input=frame)
                print(f"[ENROLLMENT] {msg}")
                if ok:
                    enrolled = True

    cap.release()
    cv2.destroyAllWindows()
    print("\nManual hardware test finished. Camera released.")


if __name__ == "__main__":
    run_manual_hardware_test()
