# gesture_controller.py — Hand Tracking, Gesture Detection & Mouse Control

import cv2
import mediapipe as mp
import numpy as np
import pyautogui
import time
from config import *

pyautogui.FAILSAFE = False  # Disable corner failsafe for uninterrupted control

# ── MediaPipe Setup ──────────────────────────────────────────────────────────
MP_SOLUTIONS_AVAILABLE = hasattr(mp, "solutions") and hasattr(mp.solutions, "hands")
if MP_SOLUTIONS_AVAILABLE:
    mp_hands   = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    mp_styles  = mp.solutions.drawing_styles
else:
    mp_hands = None
    mp_drawing = None
    mp_styles = None

# Landmark indices (MediaPipe 21-point hand model)
WRIST         = 0
THUMB_TIP     = 4;  THUMB_IP = 3;   THUMB_MCP = 2
INDEX_TIP     = 8;  INDEX_PIP = 6;  INDEX_MCP = 5
MIDDLE_TIP    = 12; MIDDLE_PIP = 10
RING_TIP      = 16; RING_PIP = 14
PINKY_TIP     = 20; PINKY_PIP = 18


class GestureController:
    def __init__(self):
        self.hands = None
        if MP_SOLUTIONS_AVAILABLE:
            self.hands = mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=MAX_NUM_HANDS,
                min_detection_confidence=MIN_DETECTION_CONFIDENCE,
                min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
            )
        else:
            print("[Gesture] MediaPipe 'solutions' API is unavailable in this version.")
            print("[Gesture] Gesture tracking is disabled. Install a legacy MediaPipe build to enable it.")

        self.cap = cv2.VideoCapture(CAMERA_INDEX)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

        # Smoothing buffer for mouse movement
        self.prev_x, self.prev_y = 0, 0
        self.smooth_x, self.smooth_y = 0, 0

        # State tracking
        self.last_gesture   = None
        self.gesture_start  = 0
        self.click_cooldown = 0
        self.scroll_cooldown = 0

        # FPS
        self.fps_time = time.time()
        self.fps      = 0

    # ── Landmark helpers ─────────────────────────────────────────────────────

    def get_landmark(self, lm_list, idx):
        """Return (x, y) pixel coords for a landmark index."""
        lm = lm_list[idx]
        return int(lm.x * CAMERA_WIDTH), int(lm.y * CAMERA_HEIGHT)

    def finger_up(self, lm_list, tip, pip):
        """Returns True if a finger is extended (tip above pip)."""
        return lm_list[tip].y < lm_list[pip].y

    def distance(self, lm_list, a, b):
        """Euclidean distance between two landmarks (normalised 0-1 space)."""
        dx = lm_list[a].x - lm_list[b].x
        dy = lm_list[a].y - lm_list[b].y
        return np.sqrt(dx**2 + dy**2)

    # ── Finger state vector ──────────────────────────────────────────────────

    def get_finger_states(self, lm_list):
        """
        Returns [thumb, index, middle, ring, pinky] as 1 (up) or 0 (down).
        Thumb is checked horizontally (left/right) rather than vertically.
        """
        thumb_up  = lm_list[THUMB_TIP].x < lm_list[THUMB_IP].x   # Right hand
        index_up  = self.finger_up(lm_list, INDEX_TIP,  INDEX_PIP)
        middle_up = self.finger_up(lm_list, MIDDLE_TIP, MIDDLE_PIP)
        ring_up   = self.finger_up(lm_list, RING_TIP,   RING_PIP)
        pinky_up  = self.finger_up(lm_list, PINKY_TIP,  PINKY_PIP)
        return [thumb_up, index_up, middle_up, ring_up, pinky_up]

    # ── Gesture recognition ──────────────────────────────────────────────────

    def detect_gesture(self, lm_list):
        """
        Map landmark data to a named gesture string.
        Returns a string key that matches GESTURE_MAP in config.py.
        """
        fingers = self.get_finger_states(lm_list)
        thumb, index, middle, ring, pinky = fingers

        pinch_dist = self.distance(lm_list, THUMB_TIP, INDEX_TIP)

        # ── Pinch (left click) ─────────────────────────────────────
        if pinch_dist < CLICK_THRESHOLD:
            return "pinch"

        # ── OK sign (double click) ─────────────────────────────────
        # Thumb + index form a circle, other fingers extended
        ok_dist = self.distance(lm_list, THUMB_TIP, INDEX_TIP)
        if ok_dist < 0.06 and middle and ring and pinky:
            return "ok_sign"

        # ── Open palm (screenshot) ─────────────────────────────────
        if thumb and index and middle and ring and pinky:
            return "open_palm"

        # ── Fist (right click) ────────────────────────────────────
        if not any(fingers):
            return "fist"

        # ── Index only (move cursor) ──────────────────────────────
        if index and not middle and not ring and not pinky:
            return "index_up"

        # ── Two fingers up (scroll up) ────────────────────────────
        if index and middle and not ring and not pinky:
            # Spread check — if index & middle are spread apart it's peace sign
            spread = self.distance(lm_list, INDEX_TIP, MIDDLE_TIP)
            if spread > 0.08:
                return "peace_sign"
            return "two_fingers_up"

        # ── Three fingers (prev slide / scroll down) ──────────────
        if index and middle and ring and not pinky:
            return "three_fingers"

        # ── Thumb up ──────────────────────────────────────────────
        if thumb and not index and not middle and not ring and not pinky:
            return "thumb_up"

        # ── Thumb down ────────────────────────────────────────────
        # Thumb points down = thumb tip below thumb MCP
        if lm_list[THUMB_TIP].y > lm_list[THUMB_MCP].y and not index and not middle:
            return "thumb_down"

        # ── Pinky only (minimize) ─────────────────────────────────
        if pinky and not index and not middle and not ring and not thumb:
            return "pinky_up"

        return None

    # ── Mouse movement ───────────────────────────────────────────────────────

    def move_mouse(self, lm_list):
        """
        Map index fingertip position to screen coordinates with smoothing.
        A configurable center active-zone is expanded to the full screen so
        the user can control a larger area with less physical movement.
        """
        ix, iy = self.get_landmark(lm_list, INDEX_TIP)

        # Normalize to 0..1
        nx = ix / max(CAMERA_WIDTH, 1)
        ny = iy / max(CAMERA_HEIGHT, 1)

        # Expand a center camera zone to full screen coordinates.
        # This increases reachable screen area without requiring large arm motion.
        min_x = ACTIVE_ZONE_MARGIN_X
        max_x = 1.0 - ACTIVE_ZONE_MARGIN_X
        min_y = ACTIVE_ZONE_MARGIN_Y
        max_y = 1.0 - ACTIVE_ZONE_MARGIN_Y

        zone_w = max(max_x - min_x, 1e-6)
        zone_h = max(max_y - min_y, 1e-6)

        zx = np.clip((nx - min_x) / zone_w, 0.0, 1.0)
        zy = np.clip((ny - min_y) / zone_h, 0.0, 1.0)

        # Acceleration curve improves large-area reach while keeping control.
        accel = max(MOUSE_ACCELERATION, 1e-3)
        cx = (zx - 0.5) * 2.0
        cy = (zy - 0.5) * 2.0
        cx = np.sign(cx) * (abs(cx) ** (1.0 / accel))
        cy = np.sign(cy) * (abs(cy) ** (1.0 / accel))

        # Sensitivity scales movement around center.
        sx = np.clip((cx * MOUSE_SENSITIVITY) / 2.0 + 0.5, 0.0, 1.0)
        sy = np.clip((cy * MOUSE_SENSITIVITY) / 2.0 + 0.5, 0.0, 1.0)

        screen_x = sx * SCREEN_WIDTH
        screen_y = sy * SCREEN_HEIGHT

        # Apply smoothing
        alpha         = 1 / MOUSE_SMOOTHING
        self.smooth_x = alpha * screen_x + (1 - alpha) * self.smooth_x
        self.smooth_y = alpha * screen_y + (1 - alpha) * self.smooth_y

        pyautogui.moveTo(int(self.smooth_x), int(self.smooth_y))

    # ── Gesture actions ──────────────────────────────────────────────────────

    def execute_gesture(self, gesture, lm_list):
        """Execute the OS action mapped to the detected gesture."""
        now = time.time()

        if gesture == "index_up":
            self.move_mouse(lm_list)

        elif gesture == "pinch" and now - self.click_cooldown > 0.6:
            pyautogui.rightClick()
            self.click_cooldown = now

        elif gesture == "ok_sign" and now - self.click_cooldown > 0.8:
            pyautogui.doubleClick()
            self.click_cooldown = now

        elif gesture == "fist" and now - self.click_cooldown > 0.6:
            pyautogui.rightClick()
            self.click_cooldown = now

        elif gesture == "two_fingers_up" and now - self.scroll_cooldown > 0.1:
            pyautogui.scroll(SCROLL_SPEED)
            self.scroll_cooldown = now

        elif gesture == "three_fingers" and now - self.scroll_cooldown > 0.1:
            pyautogui.scroll(-SCROLL_SPEED)
            self.scroll_cooldown = now

        elif gesture == "open_palm" and now - self.click_cooldown > 1.5:
            pyautogui.screenshot().save("screenshot.png")
            self.click_cooldown = now

        elif gesture == "thumb_up" and now - self.click_cooldown > 0.5:
            pyautogui.press("volumeup")
            self.click_cooldown = now

        elif gesture == "thumb_down" and now - self.click_cooldown > 0.5:
            pyautogui.press("volumedown")
            self.click_cooldown = now

        elif gesture == "peace_sign" and now - self.click_cooldown > 0.8:
            pyautogui.press("right")   # Next slide in PPT
            self.click_cooldown = now

        elif gesture == "pinky_up" and now - self.click_cooldown > 1.0:
            pyautogui.hotkey("win", "down")   # Minimize window
            self.click_cooldown = now

    # ── Main processing loop ─────────────────────────────────────────────────

    def process_frame(self):
        """
        Capture one frame, detect hands, draw landmarks, return
        (frame, gesture_name) for display.
        """
        ret, frame = self.cap.read()
        if not ret:
            return None, None

        frame = cv2.flip(frame, 1)   # Mirror so it feels natural

        if self.hands is None:
            cv2.putText(
                frame,
                "Gesture disabled (MediaPipe API mismatch)",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 0, 255),
                2,
            )
            return frame, None

        rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.hands.process(rgb)
        rgb.flags.writeable = True

        gesture = None

        if results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                lm_list = hand_lms.landmark

                # Draw skeleton overlay
                if SHOW_LANDMARKS:
                    mp_drawing.draw_landmarks(
                        frame, hand_lms, mp_hands.HAND_CONNECTIONS,
                        mp_styles.get_default_hand_landmarks_style(),
                        mp_styles.get_default_hand_connections_style(),
                    )

                gesture = self.detect_gesture(lm_list)
                if gesture:
                    self.execute_gesture(gesture, lm_list)

        # ── FPS counter ──────────────────────────────────────────
        if SHOW_FPS:
            now = time.time()
            self.fps = 1 / (now - self.fps_time + 1e-6)
            self.fps_time = now
            cv2.putText(frame, f"FPS: {int(self.fps)}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, FONT_SCALE, OVERLAY_COLOR, 2)

        # ── Gesture label ─────────────────────────────────────────
        if SHOW_GESTURE_LABEL and gesture:
            cv2.putText(frame, f"Gesture: {gesture}", (10, 65),
                        cv2.FONT_HERSHEY_SIMPLEX, FONT_SCALE, OVERLAY_COLOR, 2)

        return frame, gesture

    def release(self):
        self.cap.release()
        if self.hands is not None:
            self.hands.close()
