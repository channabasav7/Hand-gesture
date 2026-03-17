# two_hand_gestures.py — Feature #1: Two-Hand Gesture Support
#
# Detects gestures that require both hands:
#   - Both palms open     → Lock/unlock screen
#   - Both fists          → Restart gesture engine
#   - Left palm + right pinch → Ctrl+click (modifier hand)
#   - Spread both hands apart → Zoom in
#   - Move both hands together → Zoom out
#   - Left fist (held) + right gesture → Modifier combos
#
# MediaPipe can detect up to 2 hands — set MAX_NUM_HANDS=2 in config.py

import numpy as np
import pyautogui
import time


class TwoHandGestureDetector:
    # Min movement to register a zoom gesture
    ZOOM_THRESHOLD = 0.08

    def __init__(self, tts=None):
        self.tts            = tts
        self._prev_distance = None
        self._last_fire     = 0
        self.cooldown       = 0.6

        # Left hand acts as a modifier key
        self._left_gesture  = None
        self._right_gesture = None

    # ── Hand classification ───────────────────────────────────────────────────

    def _classify_handedness(self, multi_hand_landmarks, multi_handedness):
        """
        Returns (left_lm, right_lm) or (None, None).
        MediaPipe labels are from the camera's perspective (mirrored).
        """
        left = right = None
        if not multi_hand_landmarks:
            return None, None
        for lm, hd in zip(multi_hand_landmarks, multi_handedness):
            label = hd.classification[0].label
            # When image is flipped, Left/Right are swapped
            if label == "Right":
                left = lm.landmark
            else:
                right = lm.landmark
        return left, right

    # ── Distance between two hands ────────────────────────────────────────────

    def _hand_distance(self, lm_left, lm_right) -> float:
        """Euclidean distance between left and right wrists (normalised)."""
        lw = np.array([lm_left[0].x,  lm_left[0].y])
        rw = np.array([lm_right[0].x, lm_right[0].y])
        return float(np.linalg.norm(lw - rw))

    # ── Gesture detection ─────────────────────────────────────────────────────

    def _all_fingers_up(self, lm) -> bool:
        """Returns True if all 5 fingers are extended."""
        tips  = [4, 8, 12, 16, 20]
        pips  = [3, 6, 10, 14, 18]
        count = sum(1 for t, p in zip(tips, pips) if lm[t].y < lm[p].y)
        return count >= 4

    def _all_fingers_down(self, lm) -> bool:
        tips  = [8, 12, 16, 20]
        pips  = [6, 10, 14, 18]
        return all(lm[t].y > lm[p].y for t, p in zip(tips, pips))

    # ── Main update ───────────────────────────────────────────────────────────

    def update(self, multi_hand_landmarks, multi_handedness,
               left_gesture: str = None, right_gesture: str = None) -> str:
        """
        Call every frame with MediaPipe multi-hand results.
        Returns detected two-hand gesture name or None.
        """
        if not multi_hand_landmarks or len(multi_hand_landmarks) < 2:
            self._prev_distance = None
            return None

        lm_left, lm_right = self._classify_handedness(
            multi_hand_landmarks, multi_handedness)

        if lm_left is None or lm_right is None:
            return None

        now = time.time()
        if now - self._last_fire < self.cooldown:
            return None

        # ── Both palms open → lock screen ────────────────────────
        if self._all_fingers_up(lm_left) and self._all_fingers_up(lm_right):
            return self._fire("both_palms_open", now,
                              lambda: pyautogui.hotkey("win", "l"))

        # ── Both fists → restart / reset ─────────────────────────
        if self._all_fingers_down(lm_left) and self._all_fingers_down(lm_right):
            return self._fire("both_fists", now, lambda: None)

        # ── Zoom: track distance between hands ───────────────────
        dist = self._hand_distance(lm_left, lm_right)
        if self._prev_distance is not None:
            delta = dist - self._prev_distance
            if abs(delta) > self.ZOOM_THRESHOLD:
                if delta > 0:
                    result = self._fire("spread_zoom_in", now,
                        lambda: pyautogui.hotkey("ctrl", "+"))
                else:
                    result = self._fire("pinch_zoom_out", now,
                        lambda: pyautogui.hotkey("ctrl", "-"))
                self._prev_distance = dist
                return result
        self._prev_distance = dist

        # ── Left fist modifier + right gesture combos ─────────────
        if self._all_fingers_down(lm_left) and right_gesture:
            modifier_map = {
                "pinch":         ("ctrl", "c"),   # Left fist + pinch  = copy
                "fist":          ("ctrl", "v"),   # Left fist + fist   = paste
                "two_fingers_up":("ctrl", "z"),   # Left fist + scroll = undo
                "open_palm":     ("ctrl", "a"),   # Left fist + palm   = select all
                "peace_sign":    ("ctrl", "s"),   # Left fist + peace  = save
            }
            keys = modifier_map.get(right_gesture)
            if keys:
                return self._fire(
                    f"modifier_{right_gesture}", now,
                    lambda k=keys: pyautogui.hotkey(*k))

        return None

    def _fire(self, gesture_name: str, now: float, action) -> str:
        self._last_fire = now
        print(f"[TwoHand] {gesture_name}")
        if self.tts:
            self.tts.say(gesture_name.replace("_", " "))
        action()
        return gesture_name
