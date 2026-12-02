import cv2

WINDOW_TITLE = "Gesture Enabled Virtual Mouse"


def draw_instructions(frame):
    """Display shortcut instructions at the top-left."""
    cv2.putText(
        frame,
        "Press 'v' for voice command or 'q' to quit",
        (10, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 0, 0),
        2,
    )


def draw_action_label(frame, text, position, color):
    """Display active gesture feedback (Left Click, Right Click, Scrolling)."""
    cv2.putText(
        frame,
        text,
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        color,
        2,
    )


def draw_cursor_indicator(frame, x_px, y_px):
    """Draw the green tracking circle on the index finger tip."""
    cv2.circle(frame, (x_px, y_px), 10, (0, 255, 0), -1)


def draw_status_bar(frame, fps, voice_status=""):
    """Display real-time FPS and voice recognition status."""
    h, w, _ = frame.shape
    cv2.putText(
        frame,
        f"FPS: {fps:.1f}",
        (w - 130, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (0, 255, 0),
        2,
    )
    if voice_status:
        cv2.putText(
            frame,
            voice_status,
            (10, h - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 165, 255),
            2,
        )