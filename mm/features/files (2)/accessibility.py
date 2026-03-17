# accessibility.py — Feature #18: Accessibility Mode
#
# High-contrast camera overlay for low-vision users.
# Audio confirmation of every gesture and command.
# Large on-screen text labels.
# Slow-mode: reduces gesture sensitivity for motor-impaired users.
# One-finger mode: all actions accessible with a single finger.

import cv2
import numpy as np
import time
from tts_feedback import TextToSpeech


# ── Accessibility profiles ────────────────────────────────────────────────────

ACCESSIBILITY_PROFILES = {
    "standard": {
        "contrast_boost":    False,
        "large_text":        False,
        "slow_mode":         False,
        "audio_every_move":  False,
        "font_scale":        0.7,
        "gesture_hold_time": 0.0,   # No extra hold required
    },
    "low_vision": {
        "contrast_boost":    True,
        "large_text":        True,
        "slow_mode":         False,
        "audio_every_move":  True,
        "font_scale":        1.2,
        "gesture_hold_time": 0.2,
    },
    "motor_impaired": {
        "contrast_boost":    False,
        "large_text":        True,
        "slow_mode":         True,
        "audio_every_move":  True,
        "font_scale":        1.0,
        "gesture_hold_time": 0.8,   # Must hold gesture 0.8s before firing
    },
    "full_assistance": {
        "contrast_boost":    True,
        "large_text":        True,
        "slow_mode":         True,
        "audio_every_move":  True,
        "font_scale":        1.4,
        "gesture_hold_time": 1.0,
    },
}


class AccessibilityManager:
    def __init__(self, tts: TextToSpeech = None, profile: str = "standard"):
        self.tts      = tts
        self._profile = ACCESSIBILITY_PROFILES[profile]
        self.name     = profile

        # Gesture hold state for motor-impaired mode
        self._hold_start = {}
        self._confirmed  = {}

        print(f"[Accessibility] Profile: {profile}")

    # ── Profile switching ─────────────────────────────────────────────────────

    def set_profile(self, name: str):
        if name not in ACCESSIBILITY_PROFILES:
            print(f"[Accessibility] Unknown profile: {name}")
            return
        self._profile = ACCESSIBILITY_PROFILES[name]
        self.name     = name
        if self.tts:
            self.tts.say(f"Accessibility: {name} mode")
        print(f"[Accessibility] Switched to: {name}")

    # ── Gesture confirmation gate ─────────────────────────────────────────────

    def confirm_gesture(self, gesture: str) -> bool:
        """
        In motor-impaired / slow mode, a gesture must be held for
        gesture_hold_time seconds before it's confirmed.
        Returns True when the gesture is ready to fire.
        """
        hold_required = self._profile["gesture_hold_time"]
        if hold_required <= 0:
            return True  # No hold needed

        now = time.time()
        if gesture not in self._hold_start:
            self._hold_start[gesture] = now
            self._confirmed[gesture]  = False
            return False

        elapsed = now - self._hold_start[gesture]
        if elapsed >= hold_required and not self._confirmed[gesture]:
            self._confirmed[gesture] = True
            if self.tts:
                self.tts.say(gesture.replace("_", " "))
            return True

        return False

    def reset_gesture(self, gesture: str):
        self._hold_start.pop(gesture, None)
        self._confirmed.pop(gesture,  None)

    # ── Frame processing ──────────────────────────────────────────────────────

    def process_frame(self, frame, gesture: str = None,
                      voice_text: str = None) -> np.ndarray:
        """
        Apply accessibility overlays to a camera frame.
        Call every frame — returns the modified frame.
        """
        if self._profile["contrast_boost"]:
            frame = self._boost_contrast(frame)

        if self._profile["large_text"]:
            frame = self._draw_large_labels(frame, gesture, voice_text)

        return frame

    def _boost_contrast(self, frame: np.ndarray) -> np.ndarray:
        """Increase contrast and brightness for low-vision users."""
        lab     = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe   = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l_eq    = clahe.apply(l)
        merged  = cv2.merge([l_eq, a, b])
        result  = cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
        # Slight brightness boost
        result  = cv2.addWeighted(result, 1.2, np.zeros_like(result), 0, 10)
        return result

    def _draw_large_labels(self, frame, gesture, voice_text) -> np.ndarray:
        """Draw large, high-contrast text labels."""
        fs = self._profile["font_scale"]
        h, w = frame.shape[:2]

        # Gesture label — bottom centre
        if gesture:
            label  = gesture.replace("_", " ").upper()
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_DUPLEX,
                                           fs, 2)
            tx = (w - tw) // 2
            ty = h - 20

            # Background rectangle for readability
            cv2.rectangle(frame, (tx - 8, ty - th - 8),
                          (tx + tw + 8, ty + 8), (0, 0, 0), -1)
            cv2.putText(frame, label, (tx, ty),
                        cv2.FONT_HERSHEY_DUPLEX, fs, (0, 255, 150), 2)

        # Voice label — top centre
        if voice_text:
            label  = f'"{voice_text[:30]}"'
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_DUPLEX,
                                           fs * 0.8, 2)
            tx = (w - tw) // 2
            ty = 40
            cv2.rectangle(frame, (tx - 8, ty - th - 8),
                          (tx + tw + 8, ty + 8), (0, 0, 0), -1)
            cv2.putText(frame, label, (tx, ty),
                        cv2.FONT_HERSHEY_DUPLEX, fs * 0.8,
                        (100, 200, 255), 2)

        # Motor-impaired: show hold progress bar
        if self._profile["gesture_hold_time"] > 0 and gesture:
            hold_req = self._profile["gesture_hold_time"]
            start    = self._hold_start.get(gesture, time.time())
            progress = min((time.time() - start) / hold_req, 1.0)
            bar_w    = int(w * 0.6)
            bar_x    = (w - bar_w) // 2
            bar_y    = h - 60
            cv2.rectangle(frame, (bar_x, bar_y),
                          (bar_x + bar_w, bar_y + 12), (60, 60, 60), -1)
            cv2.rectangle(frame, (bar_x, bar_y),
                          (bar_x + int(bar_w * progress), bar_y + 12),
                          (0, 200, 100), -1)
            cv2.putText(frame, "Hold...", (bar_x, bar_y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)

        return frame
