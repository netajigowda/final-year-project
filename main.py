"""
Main entry point for Intelligent Multimodal Computer Control (Part 1 + Part 2 + Part 3).

Integrates HandDetector, GestureRecognizer, and VirtualMouse to capture webcam frames,
detect 21 hand landmarks, recognize hand gestures in real-time, execute safe OS mouse actions,
and display real-time status overlays.
"""

import sys
import cv2

from gesture.hand_detector import HandDetector
from gesture.gesture_recognizer import GestureRecognizer
from mouse.virtual_mouse import VirtualMouse
from utils.logger import logger


def main() -> None:
    """
    Main execution loop for camera feed, hand detection, gesture recognition,
    virtual mouse control, and real-time screen display.
    """
    logger.info("Starting Part 3: Virtual Mouse Control System...")

    # 1. Initialize HandDetector with MediaPipe error handling
    try:
        detector = HandDetector(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
    except Exception as err:
        logger.critical(f"MediaPipe initialization failure: {err}")
        print("\n[ERROR] Could not initialize MediaPipe hand detector.")
        sys.exit(1)

    # 2. Initialize GestureRecognizer
    try:
        recognizer = GestureRecognizer(config_path="config/config.json")
    except Exception as err:
        logger.error(f"GestureRecognizer initialization warning: {err}")
        recognizer = GestureRecognizer()

    # 3. Initialize VirtualMouse
    try:
        mouse = VirtualMouse(config_path="config/config.json")
    except Exception as err:
        logger.error(f"VirtualMouse initialization warning: {err}")
        mouse = VirtualMouse()

    # 4. Basic error handling for webcam availability
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        logger.error("Webcam unavailable: Unable to open camera device index 0.")
        print("\n[ERROR] Webcam is unavailable or disabled. Please check your camera.")
        mouse.cleanup()
        detector.close()
        sys.exit(1)

    logger.info("Webcam opened successfully. Press 'Q' or 'ESC' in the window to exit.")

    window_title = "Multimodal Computer Control - Part 3 Virtual Mouse"

    try:
        while True:
            # Read frame from webcam
            success, frame = cap.read()

            if not success or frame is None:
                logger.warning("Camera read failure: Failed to grab frame from webcam.")
                cv2.waitKey(100)
                if not cap.isOpened():
                    logger.error("Webcam connection dropped.")
                    break
                continue

            # Flip frame horizontally to behave like a mirror
            frame = cv2.flip(frame, 1)

            # Pass frame to HandDetector to detect hands and draw landmarks
            frame = detector.find_hands(frame, draw=True)

            # Check hand detection status
            is_detected = detector.has_hand_detected()

            if is_detected:
                status_text = "Hand Detected"
                status_color = (0, 255, 0)  # Green

                # Extract landmark positions for primary hand
                landmarks = detector.find_positions(frame, hand_no=0)

                # Recognize gesture
                g_result = recognizer.recognize_gesture(landmarks)
                gesture_name = g_result["gesture"]
                confidence = g_result["confidence"]

                # Process virtual mouse action
                m_result = mouse.process_gesture(gesture_name, landmarks, frame.shape)
                mouse_status = m_result["mouse_status"]
                mouse_action = m_result["action"]

            else:
                status_text = "No Hand Detected"
                status_color = (0, 0, 255)  # Red
                gesture_name = "UNKNOWN"
                confidence = 0.0
                recognizer.reset_history()

                # Process VirtualMouse idle state
                m_result = mouse.process_gesture("UNKNOWN", [], frame.shape)
                mouse_status = m_result["mouse_status"]
                mouse_action = m_result["action"]

            # Render Status Overlay
            cv2.putText(
                frame,
                f"Status: {status_text}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                status_color,
                2,
                cv2.LINE_AA,
            )

            # Render Gesture Overlay
            gesture_color = (255, 255, 0) if gesture_name != "UNKNOWN" else (200, 200, 200)
            cv2.putText(
                frame,
                f"Gesture: {gesture_name}",
                (20, 75),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                gesture_color,
                2,
                cv2.LINE_AA,
            )

            # Render Confidence Overlay
            conf_text = f"Confidence: {confidence:.2f}" if gesture_name != "UNKNOWN" else "Confidence: --"
            cv2.putText(
                frame,
                conf_text,
                (20, 105),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

            # Render Mouse Status Overlay
            m_color = (0, 255, 255) if mouse_status == "ACTIVE" else (150, 150, 150)
            cv2.putText(
                frame,
                f"Mouse: {mouse_status}",
                (20, 135),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                m_color,
                2,
                cv2.LINE_AA,
            )

            # Render Mouse Action Overlay
            cv2.putText(
                frame,
                f"Action: {mouse_action}",
                (20, 165),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

            # Render OpenCV display window
            cv2.imshow(window_title, frame)

            # Exit when user presses 'Q' or 'ESC' (Keycode 27)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), ord("Q"), 27):
                logger.info("Exit requested by user ('Q' or 'ESC' key pressed).")
                break

    except KeyboardInterrupt:
        logger.info("Application interrupted by user (Ctrl+C).")
    except Exception as e:
        logger.error(f"Unexpected error in main video loop: {e}")
    finally:
        # Emergency Cleanup: Ensure mouse button is released before closing
        logger.info("Releasing camera, mouse drag state, and closing resources...")
        mouse.cleanup()
        cap.release()
        detector.close()
        cv2.destroyAllWindows()
        logger.info("Resources released cleanly.")


if __name__ == "__main__":
    main()
