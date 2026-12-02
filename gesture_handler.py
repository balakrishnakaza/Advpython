import math
import os
import time
import urllib.request
import cv2
import mediapipe as mp
import pyautogui
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from ui_utils import draw_action_label, draw_cursor_indicator

# Remove PyAutoGUI's default 0.1s delay to maintain smooth FPS
pyautogui.PAUSE = 0
pyautogui.FAILSAFE = True  # Move cursor to top-left screen corner to abort

MODEL_FILENAME = "hand_landmarker.task"
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

# Standard 21-point MediaPipe hand skeleton connections
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
]


class GestureHandler:
    def __init__(
        self,
        detection_conf=0.5,
        tracking_conf=0.5,
        smoothing=0.25,
        click_threshold=0.035,
        click_cooldown=0.4,
    ):
        model_path = self._ensure_model()

        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=1,
            min_hand_detection_confidence=detection_conf,
            min_hand_presence_confidence=detection_conf,
            min_tracking_confidence=tracking_conf,
        )
        self.landmarker = vision.HandLandmarker.create_from_options(options)

        self.screen_width, self.screen_height = pyautogui.size()
        self.smoothing = smoothing
        self.click_threshold = click_threshold
        self.click_cooldown = click_cooldown

        self.prev_x, self.prev_y = pyautogui.position()
        self.last_left_click = 0.0
        self.last_right_click = 0.0
        self._start_time = time.monotonic()
        self._last_timestamp_ms = -1

    @staticmethod
    def _ensure_model():
        model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), MODEL_FILENAME)
        if not os.path.exists(model_path):
            print(f"Downloading {MODEL_FILENAME}...")
            urllib.request.urlretrieve(MODEL_URL, model_path)
            print("Model downloaded successfully.")
        return model_path

    @staticmethod
    def _distance(lm1, lm2):
        return math.hypot(lm1.x - lm2.x, lm1.y - lm2.y)

    @staticmethod
    def _is_open_palm(landmarks):
        """Return True when index, middle, ring, and pinky fingers are extended."""
        finger_tips = [8, 12, 16, 20]
        finger_pips = [6, 10, 14, 18]
        return all(
            landmarks[tip].y < landmarks[pip].y
            for tip, pip in zip(finger_tips, finger_pips)
        )

    @staticmethod
    def _draw_hand_skeleton(frame, landmarks):
        """Draw hand connections (white) and landmarks (red)."""
        h, w, _ = frame.shape
        points = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]
        for start_idx, end_idx in HAND_CONNECTIONS:
            cv2.line(frame, points[start_idx], points[end_idx], (255, 255, 255), 2)
        for px, py in points:
            cv2.circle(frame, (px, py), 4, (0, 0, 255), -1)

    def process(self, frame):
        """Detect hand landmarks, execute mouse controls, and annotate frame."""
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        timestamp_ms = int((time.monotonic() - self._start_time) * 1000)
        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms

        results = self.landmarker.detect_for_video(mp_image, timestamp_ms)

        if not results.hand_landmarks:
            return frame

        now = time.time()
        h, w, _ = frame.shape

        for lm in results.hand_landmarks:
            self._draw_hand_skeleton(frame, lm)

            thumb_tip = lm[4]
            index_tip = lm[8]
            middle_tip = lm[12]

            # Draw green marker on index finger tip
            draw_cursor_indicator(frame, int(index_tip.x * w), int(index_tip.y * h))

            # Map normalized coordinates to screen with smoothing
            target_x = max(1, min(self.screen_width - 2, int(index_tip.x * self.screen_width)))
            target_y = max(1, min(self.screen_height - 2, int(index_tip.y * self.screen_height)))

            curr_x = int(self.prev_x + (target_x - self.prev_x) * self.smoothing)
            curr_y = int(self.prev_y + (target_y - self.prev_y) * self.smoothing)
            pyautogui.moveTo(curr_x, curr_y)
            self.prev_x, self.prev_y = curr_x, curr_y

            # 1. Left Click: pinch index finger and thumb together
            dist_left = self._distance(index_tip, thumb_tip)
            if dist_left < self.click_threshold:
                draw_action_label(frame, "Left Click", (10, 65), (0, 255, 0))
                if now - self.last_left_click > self.click_cooldown:
                    pyautogui.click()
                    self.last_left_click = now
                continue

            # 2. Right Click: touch index and middle fingertips together
            dist_right = self._distance(index_tip, middle_tip)
            if dist_right < self.click_threshold:
                draw_action_label(frame, "Right Click", (10, 95), (255, 0, 0))
                if now - self.last_right_click > self.click_cooldown:
                    pyautogui.rightClick()
                    self.last_right_click = now
                continue

            # 3. Scrolling: open palm vertical index-thumb spread
            if self._is_open_palm(lm):
                scroll_delta = (index_tip.y - thumb_tip.y) * 100
                if abs(scroll_delta) > 8:
                    pyautogui.scroll(-int(scroll_delta * 2))
                    draw_action_label(frame, "Scrolling", (10, 125), (0, 255, 255))

        return frame

    def close(self):
        self.landmarker.close()