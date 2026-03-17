# profile_manager.py — Feature #9 + #19: App-Aware Profiles & Profile Switching
#
# Each profile has its own gesture map, voice commands, and sensitivity settings.
# Profiles auto-switch based on the active window title.
# Users can also switch manually by voice: "switch to presentation mode"

import json
import os
import pygetwindow as gw

PROFILES_DIR = "profiles"

# ── Built-in profiles ────────────────────────────────────────────────────────
DEFAULT_PROFILES = {
    "default": {
        "description": "General use — mouse, click, scroll",
        "window_keywords": [],          # Always fallback to this
        "sensitivity": 1.5,
        "smoothing": 7,
        "gesture_map": {
            "index_up":       "move_mouse",
            "pinch":          "left_click",
            "fist":           "right_click",
            "two_fingers_up": "scroll_up",
            "three_fingers":  "scroll_down",
            "open_palm":      "take_screenshot",
            "thumb_up":       "volume_up",
            "thumb_down":     "volume_down",
            "peace_sign":     "next_slide",
            "ok_sign":        "double_click",
            "pinky_up":       "minimize_window",
        },
        "voice_overrides": {},
    },

    "presentation": {
        "description": "PowerPoint / presentation mode",
        "window_keywords": ["powerpoint", "impress", "keynote", "presenter"],
        "sensitivity": 1.0,
        "smoothing": 5,
        "gesture_map": {
            "index_up":       "move_mouse",
            "pinch":          "left_click",
            "peace_sign":     "ppt_next_slide",
            "three_fingers":  "ppt_prev_slide",
            "open_palm":      "ppt_black_screen",
            "fist":           "ppt_end",
            "thumb_up":       "volume_up",
            "thumb_down":     "volume_down",
            "ok_sign":        "ppt_zoom_in",
            "pinky_up":       "ppt_start",
        },
        "voice_overrides": {
            "next":           "ppt_next_slide",
            "back":           "ppt_prev_slide",
            "black":          "ppt_black_screen",
            "start":          "ppt_start",
            "end":            "ppt_end",
        },
    },

    "writing": {
        "description": "Word / text editing mode",
        "window_keywords": ["word", "notepad", "sublime", "vscode", "writer"],
        "sensitivity": 1.2,
        "smoothing": 8,
        "gesture_map": {
            "index_up":       "move_mouse",
            "pinch":          "left_click",
            "fist":           "right_click",
            "two_fingers_up": "scroll_up",
            "three_fingers":  "scroll_down",
            "ok_sign":        "double_click",
            "open_palm":      "generic_select_all",
            "peace_sign":     "word_bold",
            "pinky_up":       "word_save",
        },
        "voice_overrides": {
            "bold":           "word_bold",
            "italic":         "word_italic",
            "save":           "word_save",
            "undo":           "word_undo",
        },
    },

    "browser": {
        "description": "Web browser mode",
        "window_keywords": ["chrome", "firefox", "edge", "opera", "brave"],
        "sensitivity": 1.5,
        "smoothing": 7,
        "gesture_map": {
            "index_up":       "move_mouse",
            "pinch":          "left_click",
            "fist":           "right_click",
            "two_fingers_up": "scroll_up",
            "three_fingers":  "scroll_down",
            "peace_sign":     "browser_forward",
            "three_fingers":  "browser_back",
            "open_palm":      "browser_new_tab",
            "pinky_up":       "browser_close_tab",
            "ok_sign":        "double_click",
        },
        "voice_overrides": {
            "new tab":        "browser_new_tab",
            "close tab":      "browser_close_tab",
            "go back":        "browser_back",
            "go forward":     "browser_forward",
            "refresh":        "browser_refresh",
        },
    },

    "gaming": {
        "description": "Gaming / media mode",
        "window_keywords": ["steam", "game", "vlc", "media player"],
        "sensitivity": 2.0,
        "smoothing": 3,
        "gesture_map": {
            "index_up":       "move_mouse",
            "pinch":          "left_click",
            "fist":           "right_click",
            "two_fingers_up": "media_next",
            "three_fingers":  "media_prev",
            "open_palm":      "media_play_pause",
            "thumb_up":       "volume_up",
            "thumb_down":     "volume_down",
            "peace_sign":     "system_alt_tab",
            "pinky_up":       "system_minimize",
        },
        "voice_overrides": {
            "play":           "media_play_pause",
            "pause":          "media_play_pause",
            "next":           "media_next",
            "back":           "media_prev",
            "mute":           "system_mute",
        },
    },
}


class ProfileManager:
    def __init__(self):
        os.makedirs(PROFILES_DIR, exist_ok=True)
        self.profiles = self._load_profiles()
        self.active_profile_name = "default"
        self.manual_override = False   # If True, auto-switch is disabled

    # ── Load / Save ──────────────────────────────────────────────────────────

    def _load_profiles(self):
        """Load from disk, merging with built-ins."""
        profiles = dict(DEFAULT_PROFILES)
        path = os.path.join(PROFILES_DIR, "custom_profiles.json")
        if os.path.exists(path):
            with open(path) as f:
                custom = json.load(f)
            profiles.update(custom)
        return profiles

    def save_profiles(self):
        path = os.path.join(PROFILES_DIR, "custom_profiles.json")
        # Only save non-default profiles to disk
        custom = {k: v for k, v in self.profiles.items()
                  if k not in DEFAULT_PROFILES}
        with open(path, "w") as f:
            json.dump(custom, f, indent=2)
        print(f"[Profile] Saved {len(custom)} custom profiles.")

    # ── Active profile helpers ────────────────────────────────────────────────

    @property
    def active(self):
        return self.profiles.get(self.active_profile_name, self.profiles["default"])

    @property
    def gesture_map(self):
        return self.active["gesture_map"]

    @property
    def sensitivity(self):
        return self.active.get("sensitivity", 1.5)

    @property
    def smoothing(self):
        return self.active.get("smoothing", 7)

    # ── Auto-switching ────────────────────────────────────────────────────────

    def auto_detect_profile(self):
        """
        Check the active window title and switch profile if a keyword matches.
        Skips if the user has manually set a profile.
        """
        if self.manual_override:
            return self.active_profile_name

        try:
            win = gw.getActiveWindow()
            if not win:
                return self.active_profile_name
            title = win.title.lower()
        except Exception:
            return self.active_profile_name

        for name, profile in self.profiles.items():
            if name == "default":
                continue
            for kw in profile.get("window_keywords", []):
                if kw in title:
                    if self.active_profile_name != name:
                        self.active_profile_name = name
                        print(f"[Profile] Auto-switched to '{name}' (window: {title[:40]})")
                    return name

        if self.active_profile_name != "default":
            self.active_profile_name = "default"
            print("[Profile] Auto-switched to 'default'")
        return "default"

    def switch_profile(self, name: str, manual: bool = False):
        """Switch to a named profile."""
        if name not in self.profiles:
            print(f"[Profile] Unknown profile: '{name}'")
            return False
        self.active_profile_name = name
        self.manual_override = manual
        print(f"[Profile] Switched to '{name}' {'(manual)' if manual else ''}")
        return True

    def list_profiles(self):
        return list(self.profiles.keys())

    # ── Custom profile creation ───────────────────────────────────────────────

    def create_profile(self, name: str, base: str = "default", **kwargs):
        """Create a new profile based on an existing one."""
        base_profile = dict(self.profiles.get(base, self.profiles["default"]))
        base_profile.update(kwargs)
        self.profiles[name] = base_profile
        self.save_profiles()
        print(f"[Profile] Created profile '{name}' based on '{base}'")
