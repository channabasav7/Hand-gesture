# gesture_macro.py — Feature #20: Gesture Macros
#
# Chain multiple actions into a single gesture or voice command.
# Macros are stored in macros/macros.json and are fully editable.
#
# Example macro:
#   trigger gesture "open_palm" held for 2s → opens Chrome, navigates to Gmail
#   voice command "presentation mode" → opens PPT + starts slideshow + dims screen

import json
import os
import time
import pyautogui
import subprocess
import sys
import threading

MACROS_FILE = "macros/macros.json"

# ── Built-in macros ───────────────────────────────────────────────────────────
DEFAULT_MACROS = {
    # Voice-triggered macros
    "presentation mode": {
        "type": "voice",
        "description": "Open PowerPoint and start slideshow",
        "steps": [
            {"action": "hotkey",   "keys": ["win", "r"]},
            {"action": "sleep",    "seconds": 0.5},
            {"action": "typewrite","text": "powerpnt\n"},
            {"action": "sleep",    "seconds": 2.0},
            {"action": "press",    "key": "f5"},
        ]
    },
    "focus mode": {
        "type": "voice",
        "description": "Close distractions and open Notepad",
        "steps": [
            {"action": "hotkey",   "keys": ["win", "d"]},
            {"action": "sleep",    "seconds": 0.3},
            {"action": "hotkey",   "keys": ["win", "r"]},
            {"action": "sleep",    "seconds": 0.3},
            {"action": "typewrite","text": "notepad\n"},
        ]
    },
    "open gmail": {
        "type": "voice",
        "description": "Open Chrome and navigate to Gmail",
        "steps": [
            {"action": "hotkey",   "keys": ["win", "r"]},
            {"action": "sleep",    "seconds": 0.4},
            {"action": "typewrite","text": "chrome https://mail.google.com\n"},
        ]
    },
    "lock and sleep": {
        "type": "voice",
        "description": "Lock screen then sleep",
        "steps": [
            {"action": "hotkey",   "keys": ["win", "l"]},
            {"action": "sleep",    "seconds": 1.0},
        ]
    },
    "screenshot and paste": {
        "type": "voice",
        "description": "Take screenshot and paste into active app",
        "steps": [
            {"action": "hotkey",   "keys": ["win", "shift", "s"]},
            {"action": "sleep",    "seconds": 1.5},
            {"action": "hotkey",   "keys": ["ctrl", "v"]},
        ]
    },

    # Gesture-triggered macros (long-hold gestures)
    "open_palm_held": {
        "type": "gesture",
        "trigger": "open_palm",
        "hold_seconds": 2.0,
        "description": "Long open palm → screenshot",
        "steps": [
            {"action": "hotkey", "keys": ["win", "shift", "s"]},
        ]
    },
    "fist_held": {
        "type": "gesture",
        "trigger": "fist",
        "hold_seconds": 1.5,
        "description": "Long fist → Alt+Tab switcher stay open",
        "steps": [
            {"action": "hotkey", "keys": ["alt", "tab"]},
            {"action": "sleep",  "seconds": 0.2},
        ]
    },
}


class MacroEngine:
    def __init__(self, tts=None):
        """tts: optional TextToSpeech instance for audio feedback."""
        os.makedirs("macros", exist_ok=True)
        self.macros    = self._load_macros()
        self.tts       = tts
        self._running  = False

        # Gesture hold tracking
        self._hold_start = {}   # gesture_name → timestamp when hold started
        self._hold_fired = {}   # gesture_name → bool, to avoid repeat fire

    # ── Load / Save ───────────────────────────────────────────────────────────

    def _load_macros(self):
        macros = dict(DEFAULT_MACROS)
        if os.path.exists(MACROS_FILE):
            with open(MACROS_FILE) as f:
                custom = json.load(f)
            macros.update(custom)
            print(f"[Macro] Loaded {len(custom)} custom macros from disk.")
        return macros

    def save_macros(self):
        os.makedirs("macros", exist_ok=True)
        custom = {k: v for k, v in self.macros.items()
                  if k not in DEFAULT_MACROS}
        with open(MACROS_FILE, "w") as f:
            json.dump(custom, f, indent=2)
        print(f"[Macro] Saved {len(custom)} custom macros.")

    # ── Step executor ─────────────────────────────────────────────────────────

    def _execute_steps(self, steps: list):
        """Run a list of action steps sequentially."""
        for step in steps:
            action = step.get("action")
            try:
                if action == "hotkey":
                    pyautogui.hotkey(*step["keys"])

                elif action == "press":
                    pyautogui.press(step["key"])

                elif action == "typewrite":
                    text = step["text"].replace("\n", "")
                    pyautogui.typewrite(text, interval=0.04)
                    if "\n" in step["text"]:
                        pyautogui.press("enter")

                elif action == "sleep":
                    time.sleep(step.get("seconds", 0.5))

                elif action == "click":
                    x = step.get("x")
                    y = step.get("y")
                    if x and y:
                        pyautogui.click(x, y)
                    else:
                        pyautogui.click()

                elif action == "scroll":
                    pyautogui.scroll(step.get("amount", 100))

                elif action == "run":
                    subprocess.Popen(step["command"], shell=True)

                elif action == "say":
                    if self.tts:
                        self.tts.say(step["text"])

            except Exception as e:
                print(f"[Macro] Step error ({action}): {e}")

    # ── Voice macro dispatch ──────────────────────────────────────────────────

    def try_voice_macro(self, text: str) -> bool:
        """
        Check if text matches a voice macro. Returns True if executed.
        """
        text = text.lower().strip()
        for name, macro in self.macros.items():
            if macro.get("type") == "voice" and name in text:
                print(f"[Macro] Running voice macro: '{name}'")
                if self.tts:
                    self.tts.say(f"Running {name}")
                threading.Thread(
                    target=self._execute_steps,
                    args=(macro["steps"],),
                    daemon=True
                ).start()
                return True
        return False

    # ── Gesture hold macro ────────────────────────────────────────────────────

    def update_gesture_hold(self, gesture: str):
        """
        Call this every frame with the current gesture.
        Fires a macro when the gesture is held long enough.
        """
        now = time.time()

        # Track hold start
        if gesture not in self._hold_start:
            self._hold_start[gesture] = now
            self._hold_fired[gesture] = False

        hold_duration = now - self._hold_start[gesture]

        for name, macro in self.macros.items():
            if (macro.get("type") == "gesture" and
                    macro.get("trigger") == gesture and
                    not self._hold_fired.get(gesture, False)):
                required = macro.get("hold_seconds", 1.5)
                if hold_duration >= required:
                    print(f"[Macro] Gesture hold macro: '{name}' (held {hold_duration:.1f}s)")
                    self._hold_fired[gesture] = True
                    threading.Thread(
                        target=self._execute_steps,
                        args=(macro["steps"],),
                        daemon=True
                    ).start()

    def reset_gesture(self, gesture: str):
        """Call when a gesture is no longer detected."""
        self._hold_start.pop(gesture, None)
        self._hold_fired.pop(gesture, None)

    # ── Add / Remove macros at runtime ───────────────────────────────────────

    def add_macro(self, name: str, steps: list, macro_type: str = "voice", **kwargs):
        self.macros[name] = {"type": macro_type, "steps": steps, **kwargs}
        self.save_macros()
        print(f"[Macro] Added macro '{name}'")

    def remove_macro(self, name: str):
        if name in self.macros and name not in DEFAULT_MACROS:
            del self.macros[name]
            self.save_macros()
            print(f"[Macro] Removed macro '{name}'")
        else:
            print(f"[Macro] Cannot remove built-in or unknown macro: '{name}'")

    def list_macros(self):
        return {name: m.get("description", "") for name, m in self.macros.items()}
