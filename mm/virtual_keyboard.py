# virtual_keyboard.py — Feature #10: Virtual On-Screen Keyboard
#
# Renders a full keyboard on the camera feed.
# Point your index finger at a key (it highlights).
# Pinch to type the key.
# Works with any app — letters are typed via pyautogui.

import cv2
import numpy as np
import pyautogui
import time


# ── Keyboard layout ───────────────────────────────────────────────────────────
ROWS = [
    ["1","2","3","4","5","6","7","8","9","0","-","=","⌫"],
    ["Q","W","E","R","T","Y","U","I","O","P","[","]"],
    ["A","S","D","F","G","H","J","K","L",";","'","↵"],
    ["Z","X","C","V","B","N","M",",",".","/"," ↑"],
    ["SPACE", "←", "→", "⌨ CLOSE"],
]

KEY_W   = 44   # Key width
KEY_H   = 44   # Key height
KEY_GAP = 4    # Gap between keys
ORIGIN_X = 30  # Keyboard top-left X on camera frame
ORIGIN_Y = 200 # Keyboard top-left Y on camera frame

WIDE_KEYS = {
    "SPACE":    200,
    "←":         60,
    "→":         60,
    "⌨ CLOSE":  90,
    "⌫":         60,
    "↵":         70,
}

HOVER_COLOR   = (0,  200, 255)
NORMAL_COLOR  = (40,  40,  40)
PRESS_COLOR   = (0,  255,  80)
TEXT_COLOR    = (255,255,255)
BG_ALPHA      = 0.6   # Keyboard transparency


class VirtualKeyboard:
    def __init__(self, camera_w: int = 640, camera_h: int = 480):
        self.camera_w  = camera_w
        self.camera_h  = camera_h
        self.active    = False
        self.caps_lock = False
        self.typed     = ""

        # Pre-compute key rects
        self.keys = self._build_keys()

        self._hovered_key   = None
        self._pressed_key   = None
        self._press_time    = 0
        self._pinch_cooldown = 0

    # ── Layout builder ────────────────────────────────────────────────────────

    def _build_keys(self):
        """Returns list of dicts: {label, x, y, w, h}"""
        keys = []
        y    = ORIGIN_Y
        for row in ROWS:
            x = ORIGIN_X
            for label in row:
                w = WIDE_KEYS.get(label, KEY_W)
                keys.append({"label": label, "x": x, "y": y, "w": w, "h": KEY_H})
                x += w + KEY_GAP
            y += KEY_H + KEY_GAP
        return keys

    # ── Hit test ──────────────────────────────────────────────────────────────

    def _hit_test(self, px: int, py: int):
        """Return the key dict under point (px, py), or None."""
        for key in self.keys:
            if (key["x"] <= px <= key["x"] + key["w"] and
                    key["y"] <= py <= key["y"] + key["h"]):
                return key
        return None

    # ── Key press ─────────────────────────────────────────────────────────────

    def _press_key(self, key):
        label = key["label"]

        if label == "⌫":
            pyautogui.press("backspace")
            if self.typed:
                self.typed = self.typed[:-1]
        elif label == "↵":
            pyautogui.press("enter")
            self.typed += "\n"
        elif label == "SPACE":
            pyautogui.press("space")
            self.typed += " "
        elif label == "←":
            pyautogui.press("left")
        elif label == "→":
            pyautogui.press("right")
        elif label == " ↑":
            self.caps_lock = not self.caps_lock
        elif label == "⌨ CLOSE":
            self.active = False
        else:
            char = label if self.caps_lock else label.lower()
            pyautogui.typewrite(char, interval=0.01)
            self.typed += char

        self._pressed_key = key
        self._press_time  = time.time()
        print(f"[VKeyboard] Typed: '{label}'")

    # ── Main update ───────────────────────────────────────────────────────────

    def update(self, frame, finger_x: int, finger_y: int, is_pinching: bool):
        """
        Call every frame with the index finger tip position.
        Draws keyboard on frame and handles key presses.
        Returns the modified frame.
        """
        if not self.active:
            return frame

        overlay = frame.copy()
        now     = time.time()

        # Hit test
        hovered = self._hit_test(finger_x, finger_y)
        self._hovered_key = hovered

        # Pinch to press (with cooldown)
        if is_pinching and hovered and now - self._pinch_cooldown > 0.4:
            self._press_key(hovered)
            self._pinch_cooldown = now

        # Draw keys
        for key in self.keys:
            is_hover   = key == self._hovered_key
            is_pressed = (key == self._pressed_key and
                          now - self._press_time < 0.15)

            if is_pressed:
                color = PRESS_COLOR
            elif is_hover:
                color = HOVER_COLOR
            else:
                color = NORMAL_COLOR

            # Semi-transparent key background
            cv2.rectangle(overlay,
                          (key["x"], key["y"]),
                          (key["x"] + key["w"], key["y"] + key["h"]),
                          color, -1)
            cv2.rectangle(frame,
                          (key["x"], key["y"]),
                          (key["x"] + key["w"], key["y"] + key["h"]),
                          color, -1)

            # Key label
            label    = key["label"]
            disp     = label if self.caps_lock else label.lower()
            font_scale = 0.4 if len(label) > 2 else 0.5
            tx       = key["x"] + key["w"]  // 2 - len(disp) * 5
            ty       = key["y"] + key["h"] // 2 + 5
            cv2.putText(frame, disp, (tx, ty),
                        cv2.FONT_HERSHEY_SIMPLEX, font_scale, TEXT_COLOR, 1)

        # Blend overlay for transparency effect
        cv2.addWeighted(overlay, BG_ALPHA, frame, 1 - BG_ALPHA, 0, frame)

        # Typed text preview
        preview = self.typed[-40:] if len(self.typed) > 40 else self.typed
        cv2.rectangle(frame, (ORIGIN_X, ORIGIN_Y - 35),
                      (self.camera_w - 30, ORIGIN_Y - 5), (20, 20, 20), -1)
        cv2.putText(frame, preview, (ORIGIN_X + 5, ORIGIN_Y - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 200), 1)

        return frame

    def toggle(self):
        self.active = not self.active
        print(f"[VKeyboard] {'ON' if self.active else 'OFF'}")
