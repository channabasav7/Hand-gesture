# gesture_controller.py — Hand Tracking, Gesture Detection & Mouse Control

import cv2
import mediapipe as mp
import numpy as np
import pyautogui
import time
from config import *
from app_commands import AppCommands
from app_commands_extended import ExtendedCommands
from zone_controller import ZoneController
from two_hand_gestures import TwoHandGestureDetector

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
                max_num_hands=max(MAX_NUM_HANDS, 2),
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
        self.command_cooldown = 0

        # Extended action handlers
        self.app_commands = AppCommands()
        self.ext_commands = ExtendedCommands()

        # Feature modules
        self.zone_controller = ZoneController(enabled=False)
        self.two_hand_detector = TwoHandGestureDetector()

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

    def _call_named_action(self, action_name):
        fn = getattr(self.app_commands, action_name, None)
        if fn is None:
            fn = getattr(self.ext_commands, action_name, None)
        if fn is not None:
            fn()

    def execute_gesture_action(self, action_name, gesture, lm_list):
        """Execute an action function name resolved from gesture/profile/zone maps."""
        now = time.time()

        if not action_name:
            return

        if action_name == "move_mouse":
            self.move_mouse(lm_list)
            return

        if action_name == "left_click" and now - self.click_cooldown > 0.35:
            pyautogui.click()
            self.click_cooldown = now
            return

        if action_name == "right_click" and now - self.click_cooldown > 0.45:
            pyautogui.rightClick()
            self.click_cooldown = now
            return

        if action_name == "double_click" and now - self.click_cooldown > 0.6:
            pyautogui.doubleClick()
            self.click_cooldown = now
            return

        if action_name == "scroll_up" and now - self.scroll_cooldown > 0.1:
            pyautogui.scroll(SCROLL_SPEED)
            self.scroll_cooldown = now
            return

        if action_name == "scroll_down" and now - self.scroll_cooldown > 0.1:
            pyautogui.scroll(-SCROLL_SPEED)
            self.scroll_cooldown = now
            return

        if action_name == "take_screenshot" and now - self.click_cooldown > 1.2:
            pyautogui.screenshot().save("screenshot.png")
            self.click_cooldown = now
            return

        if action_name == "volume_up" and now - self.click_cooldown > 0.35:
            pyautogui.press("volumeup")
            self.click_cooldown = now
            return

        if action_name == "volume_down" and now - self.click_cooldown > 0.35:
            pyautogui.press("volumedown")
            self.click_cooldown = now
            return

        if action_name == "next_slide" and now - self.command_cooldown > 0.6:
            pyautogui.press("right")
            self.command_cooldown = now
            return

        if action_name == "prev_slide" and now - self.command_cooldown > 0.6:
            pyautogui.press("left")
            self.command_cooldown = now
            return

        if action_name == "minimize_window" and now - self.command_cooldown > 0.8:
            pyautogui.hotkey("win", "down")
            self.command_cooldown = now
            return

        if now - self.command_cooldown > 0.3:
            self._call_named_action(action_name)
            self.command_cooldown = now

    def toggle_zone_mode(self):
        self.zone_controller.toggle()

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

        active_zone = self.zone_controller.active_zone

        if results.multi_hand_landmarks:
            # Draw all detected hands
            if SHOW_LANDMARKS:
                for hand_lms in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(
                        frame, hand_lms, mp_hands.HAND_CONNECTIONS,
                        mp_styles.get_default_hand_landmarks_style(),
                        mp_styles.get_default_hand_connections_style(),
                    )

            # Two-hand features take priority when two hands are present
            two_hand_gesture = None
            if len(results.multi_hand_landmarks) >= 2 and results.multi_handedness:
                two_hand_gesture = self.two_hand_detector.update(
                    results.multi_hand_landmarks,
                    results.multi_handedness,
                )

            # Use the first hand for single-hand gesture + zone routing
            primary_lm = results.multi_hand_landmarks[0].landmark
            ix, iy = self.get_landmark(primary_lm, INDEX_TIP)
            nx = ix / max(CAMERA_WIDTH, 1)
            ny = iy / max(CAMERA_HEIGHT, 1)
            active_zone = self.zone_controller.get_zone(nx, ny)
            self.zone_controller.active_zone = active_zone

            single_gesture = self.detect_gesture(primary_lm)

            if two_hand_gesture:
                gesture = two_hand_gesture
            elif single_gesture:
                action_name = GESTURE_MAP.get(single_gesture)
                action_name = self.zone_controller.get_action(
                    active_zone, single_gesture, GESTURE_MAP
                )
                self.execute_gesture_action(action_name, single_gesture, primary_lm)
                gesture = single_gesture

        self.zone_controller.draw_zones(frame, active_zone=active_zone)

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
