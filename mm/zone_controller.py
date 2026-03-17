# zone_controller.py — Feature #3: Gesture Sensitivity Zones
#
# Divides the camera frame into spatial zones.
# Each zone can have different gesture meanings or actions.
#
# Default zone layout (can be customised in config):
#
#   ┌─────────────────────────────────┐
#   │         TOP ZONE                │  → Media controls
#   ├──────────┬──────────┬───────────┤
#   │  LEFT    │  CENTER  │   RIGHT   │
#   │  ZONE    │  ZONE    │   ZONE    │
#   │ Shortcuts│  Mouse   │ Scroll /  │
#   │          │  Control │  Slides   │
#   ├──────────┴──────────┴───────────┤
#   │         BOTTOM ZONE             │  → System controls
#   └─────────────────────────────────┘

import cv2
import numpy as np
import pyautogui
from config import CAMERA_WIDTH, CAMERA_HEIGHT, OVERLAY_COLOR


# ── Zone definitions ──────────────────────────────────────────────────────────
# Each zone: name, x_start%, y_start%, x_end%, y_end% (0.0 – 1.0 of frame)

ZONES = {
    "top":    {"x0": 0.0, "y0": 0.0,  "x1": 1.0, "y1": 0.20, "color": (80, 200, 255)},
    "left":   {"x0": 0.0, "y0": 0.20, "x1": 0.25,"y1": 0.80, "color": (255, 160,  80)},
    "center": {"x0": 0.25,"y0": 0.20, "x1": 0.75,"y1": 0.80, "color": (80, 255, 120)},
    "right":  {"x0": 0.75,"y0": 0.20, "x1": 1.0, "y1": 0.80, "color": (200,  80, 255)},
    "bottom": {"x0": 0.0, "y0": 0.80, "x1": 1.0, "y1": 1.0,  "color": (255,  80, 120)},
}

# Zone-specific gesture overrides
# Format: zone_name → {gesture_name: action_fn_name}
ZONE_GESTURE_OVERRIDES = {
    "top": {
        "pinch":          "media_play_pause",
        "two_fingers_up": "media_next",
        "three_fingers":  "media_prev",
        "thumb_up":       "system_volume_up",
        "thumb_down":     "system_volume_down",
        "open_palm":      "system_mute",
        "peace_sign":     "media_next",
    },
    "left": {
        "pinch":          "generic_copy",
        "fist":           "generic_paste",
        "open_palm":      "generic_select_all",
        "peace_sign":     "word_bold",
        "three_fingers":  "word_italic",
        "thumb_up":       "word_undo",
        "thumb_down":     "word_redo",
        "ok_sign":        "word_save",
    },
    "center": {
        # Default behavior — use main gesture_map from profile
    },
    "right": {
        "two_fingers_up": "ppt_next_slide",
        "three_fingers":  "ppt_prev_slide",
        "pinch":          "left_click",
        "open_palm":      "ppt_black_screen",
        "peace_sign":     "ppt_zoom_in",
        "ok_sign":        "ppt_zoom_out",
        "fist":           "ppt_end",
    },
    "bottom": {
        "pinch":          "system_minimize",
        "fist":           "system_close_window",
        "open_palm":      "system_screenshot",
        "thumb_up":       "system_maximize",
        "peace_sign":     "system_alt_tab",
        "three_fingers":  "system_task_manager",
        "ok_sign":        "system_lock",
    },
}

ZONE_LABELS = {
    "top":    "MEDIA",
    "left":   "SHORTCUTS",
    "center": "MOUSE",
    "right":  "SLIDES",
    "bottom": "SYSTEM",
}


class ZoneController:
    def __init__(self, enabled: bool = False):
        """
        enabled: False = zones are off, gestures use default mapping.
        Toggle with .toggle() or key press.
        """
        self.enabled      = enabled
        self.active_zone  = "center"
        self.show_overlay = True

    # ── Zone detection ────────────────────────────────────────────────────────

    def get_zone(self, norm_x: float, norm_y: float) -> str:
        """Return zone name for normalised (0-1) finger position."""
        for name, z in ZONES.items():
            if z["x0"] <= norm_x <= z["x1"] and z["y0"] <= norm_y <= z["y1"]:
                return name
        return "center"

    def get_action(self, zone: str, gesture: str,
                   profile_gesture_map: dict) -> str:
        """
        Return the action function name for a gesture in a given zone.
        Zone overrides take priority over the profile gesture map.
        """
        if not self.enabled or zone == "center":
            return profile_gesture_map.get(gesture)

        zone_map = ZONE_GESTURE_OVERRIDES.get(zone, {})
        if gesture in zone_map:
            return zone_map[gesture]
        return profile_gesture_map.get(gesture)

    # ── Visual overlay ────────────────────────────────────────────────────────

    def draw_zones(self, frame, active_zone: str = None) -> None:
        """Draw semi-transparent zone grid onto the camera frame."""
        if not self.show_overlay or not self.enabled:
            return

        h, w = frame.shape[:2]
        overlay = frame.copy()

        for name, z in ZONES.items():
            x0 = int(z["x0"] * w);  y0 = int(z["y0"] * h)
            x1 = int(z["x1"] * w);  y1 = int(z["y1"] * h)
            color = z["color"]
            alpha = 0.35 if name == active_zone else 0.12

            cv2.rectangle(overlay, (x0, y0), (x1, y1), color, -1)
            cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
            overlay = frame.copy()

            # Zone border
            thickness = 2 if name == active_zone else 1
            cv2.rectangle(frame, (x0, y0), (x1, y1), color, thickness)

            # Zone label
            label = ZONE_LABELS.get(name, name.upper())
            cx    = (x0 + x1) // 2 - len(label) * 4
            cy    = (y0 + y1) // 2
            cv2.putText(frame, label, (cx, cy),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)

    def toggle(self):
        self.enabled = not self.enabled
        print(f"[Zones] {'ON' if self.enabled else 'OFF'}")

    def toggle_overlay(self):
        self.show_overlay = not self.show_overlay
