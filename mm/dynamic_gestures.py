# dynamic_gestures.py — Feature #4: Dynamic / Motion-Based Gestures
#
# Detects gestures based on MOVEMENT rather than static hand shape:
#   - Swipe left / right → Alt+Tab or browser navigation
#   - Swipe up / down → maximize / minimize
#   - Circle motion (clockwise) → open start menu
#   - Circle motion (counter-clockwise) → close window
#   - Hand shake → Undo (Ctrl+Z)
#   - Fast up flick → Page Up
#   - Fast down flick → Page Down

import numpy as np
import pyautogui
import time
from collections import deque


class DynamicGestureDetector:
    # How many frames of history to track
    HISTORY_LEN  = 25
    # Min distance (normalised 0-1) to register as a swipe
    SWIPE_THRESH = 0.18
    # Min velocity for shake detection
    SHAKE_THRESH = 0.04
    # Cooldown between gestures (seconds)
    COOLDOWN     = 0.7

    def __init__(self, tts=None):
        self.tts        = tts
        # Deque of (x, y, timestamp) in normalised coords
        self.history    = deque(maxlen=self.HISTORY_LEN)
        self.last_fire  = 0
        self.last_dynamic = None

    # ── Trajectory analysis ───────────────────────────────────────────────────

    def _trajectory(self):
        """Returns numpy array of (x, y) from history."""
        if len(self.history) < 5:
            return None
        pts = np.array([(p[0], p[1]) for p in self.history])
        return pts

    def _displacement(self):
        """Total displacement vector from first to last point."""
        pts = self._trajectory()
        if pts is None:
            return np.zeros(2)
        return pts[-1] - pts[0]

    def _path_length(self):
        """Total arc length of the path."""
        pts = self._trajectory()
        if pts is None:
            return 0.0
        diffs = np.diff(pts, axis=0)
        return float(np.sum(np.linalg.norm(diffs, axis=1)))

    def _is_shake(self):
        """Detect rapid direction reversals (shake)."""
        pts = self._trajectory()
        if pts is None or len(pts) < 8:
            return False
        dx = np.diff(pts[:, 0])
        sign_changes = np.sum(np.diff(np.sign(dx)) != 0)
        max_excursion = np.max(np.abs(pts[:, 0] - pts[0, 0]))
        return sign_changes >= 4 and max_excursion > 0.06

    def _is_circle(self):
        """Detect circular motion. Returns 'cw', 'ccw', or None."""
        pts = self._trajectory()
        if pts is None or len(pts) < 15:
            return None

        # Rough centre of the path
        centre = pts.mean(axis=0)
        angles = np.arctan2(pts[:, 1] - centre[1], pts[:, 0] - centre[0])

        # Unwrap and check total rotation
        angles_unwrapped = np.unwrap(angles)
        total_rotation   = angles_unwrapped[-1] - angles_unwrapped[0]

        path_len = self._path_length()
        displacement = np.linalg.norm(self._displacement())

        # Circle criterion: path is long, displacement is short (comes back)
        if path_len > 0.4 and displacement < 0.12:
            if total_rotation > 3.5:    # ~200 degrees CW
                return "cw"
            elif total_rotation < -3.5: # ~200 degrees CCW
                return "ccw"
        return None

    # ── Gesture detection ─────────────────────────────────────────────────────

    def update(self, norm_x: float, norm_y: float) -> str:
        """
        Call every frame with index finger position in 0-1 normalised coords.
        Returns the detected dynamic gesture name or None.
        """
        now = time.time()
        self.history.append((norm_x, norm_y, now))

        if now - self.last_fire < self.COOLDOWN:
            return None

        gesture = None
        disp    = self._displacement()
        dx, dy  = disp[0], disp[1]
        path    = self._path_length()

        # ── Circle ──────────────────────────────────────────────
        circle = self._is_circle()
        if circle == "cw":
            gesture = "circle_cw"
        elif circle == "ccw":
            gesture = "circle_ccw"

        # ── Shake ───────────────────────────────────────────────
        elif self._is_shake():
            gesture = "shake"

        # ── Swipe (only if it's a mostly-straight motion) ──────
        elif path > self.SWIPE_THRESH:
            ratio = np.linalg.norm(disp) / (path + 1e-6)
            if ratio > 0.65:   # Fairly straight
                if abs(dx) > abs(dy):
                    gesture = "swipe_right" if dx > 0 else "swipe_left"
                else:
                    gesture = "swipe_down" if dy > 0 else "swipe_up"

        if gesture:
            self.last_fire    = now
            self.last_dynamic = gesture
            self._execute(gesture)
            self.history.clear()

        return gesture

    # ── Action executor ───────────────────────────────────────────────────────

    def _execute(self, gesture: str):
        print(f"[DynamicGesture] {gesture}")
        if self.tts:
            self.tts.say(gesture.replace("_", " "))

        actions = {
            "swipe_left":   lambda: pyautogui.hotkey("alt", "left"),      # Browser back
            "swipe_right":  lambda: pyautogui.hotkey("alt", "right"),     # Browser forward
            "swipe_up":     lambda: pyautogui.hotkey("win", "up"),        # Maximize
            "swipe_down":   lambda: pyautogui.hotkey("win", "down"),      # Minimize
            "shake":        lambda: pyautogui.hotkey("ctrl", "z"),        # Undo
            "circle_cw":    lambda: pyautogui.hotkey("win"),              # Start menu
            "circle_ccw":   lambda: pyautogui.hotkey("alt", "f4"),       # Close window
        }
        fn = actions.get(gesture)
        if fn:
            fn()
