# tts_feedback.py — Feature #18: Audio Feedback via Text-to-Speech
#
# Provides voice confirmation for gestures and commands.
# Non-blocking — speech runs in a background thread so it never
# freezes the camera loop.
#
# Usage:
#   tts = TextToSpeech()
#   tts.say("Left click")
#   tts.say("Volume up", priority=True)   # Interrupt current speech

import pyttsx3
import threading
import queue
import time


class TextToSpeech:
    def __init__(self, rate: int = 175, volume: float = 0.9,
                 voice_index: int = 0, enabled: bool = True):
        """
        rate        : words per minute (default 175)
        volume      : 0.0 – 1.0
        voice_index : 0 = first installed voice (usually English)
        enabled     : set False to silence all output
        """
        self.enabled = enabled
        self._queue  = queue.Queue()
        self._stop   = False

        try:
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate",   rate)
            self._engine.setProperty("volume", volume)
            voices = self._engine.getProperty("voices")
            if voices and voice_index < len(voices):
                self._engine.setProperty("voice", voices[voice_index].id)
            self._available = True
        except Exception as e:
            print(f"[TTS] Could not init pyttsx3: {e}")
            self._available = False

        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        while not self._stop:
            try:
                text = self._queue.get(timeout=0.2)
                if self._available and self.enabled:
                    self._engine.say(text)
                    self._engine.runAndWait()
            except queue.Empty:
                pass
            except Exception as e:
                print(f"[TTS] Error: {e}")

    def say(self, text: str, priority: bool = False):
        """
        Queue a phrase to be spoken.
        priority=True clears the queue first (interrupt current).
        """
        if not self.enabled or not text:
            return
        if priority:
            while not self._queue.empty():
                try:
                    self._queue.get_nowait()
                except queue.Empty:
                    break
        self._queue.put(text)

    def set_enabled(self, value: bool):
        self.enabled = value

    def set_rate(self, rate: int):
        if self._available:
            self._engine.setProperty("rate", rate)

    def stop(self):
        self._stop = True


# ── Gesture feedback phrases ──────────────────────────────────────────────────
# Map gesture names to short spoken confirmations.
GESTURE_PHRASES = {
    "pinch":          "click",
    "ok_sign":        "double click",
    "fist":           "right click",
    "two_fingers_up": "scroll up",
    "three_fingers":  "scroll down",
    "open_palm":      "screenshot",
    "thumb_up":       "volume up",
    "thumb_down":     "volume down",
    "peace_sign":     "next slide",
    "pinky_up":       "minimize",
}
