import time
import cv2
from gesture_handler import GestureHandler
from ui_utils import WINDOW_TITLE, draw_instructions, draw_status_bar
from voice_handler import VoiceHandler


def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    gesture_handler = GestureHandler()
    voice_handler = VoiceHandler()
    prev_time = time.time()

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Error: Failed to grab frame.")
                break

            # Mirror frame for natural cursor movement
            frame = cv2.flip(frame, 1)

            # Detect hand gestures and perform mouse actions
            frame = gesture_handler.process(frame)

            # Calculate real-time FPS
            curr_time = time.time()
            fps = 1.0 / max(curr_time - prev_time, 1e-6)
            prev_time = curr_time

            # Render overlays
            draw_instructions(frame)
            draw_status_bar(frame, fps, voice_handler.get_status())

            cv2.imshow(WINDOW_TITLE, frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("v"):
                voice_handler.trigger_async()
            elif key == ord("q"):
                break
    finally:
        gesture_handler.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()