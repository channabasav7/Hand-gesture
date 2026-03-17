# dictation_mode.py — Feature #7: Dictation Mode
#
# Say "start dictation" → everything you say is typed into the active app.
# Say "stop dictation"  → returns to command mode.
# Say "new line"        → presses Enter.
# Say "delete that"     → deletes the last typed word.
# Say "clear all"       → selects all and deletes.
#
# Supports both online (Google) and offline (Whisper) recognition.

import speech_recognition as sr
import pyautogui
import threading
import time
import queue

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False


class DictationMode:
    """
    Maintains a dictation session.  Call start_dictation() / stop_dictation()
    to toggle, or flip self.active directly.
    """

    STOP_PHRASES = {"stop dictation", "stop typing", "end dictation",
                    "exit dictation", "cancel dictation"}

    DICTATION_COMMANDS = {
        "new line":       lambda: pyautogui.press("enter"),
        "new paragraph":  lambda: (pyautogui.press("enter"), pyautogui.press("enter")),
        "delete that":    lambda: pyautogui.hotkey("ctrl", "backspace"),
        "backspace":      lambda: pyautogui.press("backspace"),
        "clear all":      lambda: (pyautogui.hotkey("ctrl", "a"), pyautogui.press("delete")),
        "comma":          lambda: pyautogui.typewrite(", ", interval=0.02),
        "period":         lambda: pyautogui.typewrite(". ", interval=0.02),
        "question mark":  lambda: pyautogui.typewrite("? ", interval=0.02),
        "exclamation":    lambda: pyautogui.typewrite("! ", interval=0.02),
        "open bracket":   lambda: pyautogui.typewrite("(", interval=0.02),
        "close bracket":  lambda: pyautogui.typewrite(")", interval=0.02),
        "tab":            lambda: pyautogui.press("tab"),
        "all caps on":    None,   # handled specially
        "all caps off":   None,
    }

    def __init__(self, use_whisper: bool = False,
                 language: str = "en-US",
                 status_callback=None):
        self.use_whisper    = use_whisper and WHISPER_AVAILABLE
        self.language       = language
        self.status_cb      = status_callback
        self.active         = False
        self.all_caps       = False
        self._running       = False
        self._thread        = None
        self._typed_history = []   # track last N typed chunks for delete

        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold         = 300
        self.recognizer.dynamic_energy_threshold = True
        self.mic = sr.Microphone()

        if self.use_whisper:
            print("[Dictation] Loading Whisper model (offline)...")
            self.whisper_model = whisper.load_model("base")
            print("[Dictation] Whisper ready.")

        with self.mic as src:
            self.recognizer.adjust_for_ambient_noise(src, duration=0.5)

    # ── Recognition ──────────────────────────────────────────────────────────

    def _recognize(self, audio) -> str:
        if self.use_whisper:
            import tempfile, os
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                f.write(audio.get_wav_data())
                tmp = f.name
            result = self.whisper_model.transcribe(tmp)
            os.unlink(tmp)
            return result["text"].strip().lower()
        else:
            return self.recognizer.recognize_google(
                audio, language=self.language
            ).strip().lower()

    # ── Dictation loop ────────────────────────────────────────────────────────

    def _dictation_loop(self):
        print("[Dictation] Session started. Say 'stop dictation' to exit.")
        if self.status_cb:
            self.status_cb("🎙 Dictating...")

        with self.mic as source:
            while self._running and self.active:
                try:
                    audio = self.recognizer.listen(source, timeout=3,
                                                   phrase_time_limit=8)
                    text  = self._recognize(audio)
                    if not text:
                        continue

                    print(f"[Dictation] Heard: '{text}'")

                    # ── Stop command ─────────────────────────────────
                    if text in self.STOP_PHRASES:
                        self.stop_dictation()
                        break

                    # ── Special dictation commands ───────────────────
                    matched = False
                    for phrase, fn in self.DICTATION_COMMANDS.items():
                        if text == phrase:
                            matched = True
                            if phrase == "all caps on":
                                self.all_caps = True
                            elif phrase == "all caps off":
                                self.all_caps = False
                            elif fn:
                                fn()
                            break

                    if not matched:
                        # Normal text — type it
                        typed = text.upper() if self.all_caps else text
                        typed += " "
                        pyautogui.typewrite(typed, interval=0.04)
                        self._typed_history.append(typed)
                        if len(self._typed_history) > 20:
                            self._typed_history.pop(0)

                except sr.WaitTimeoutError:
                    pass
                except sr.UnknownValueError:
                    pass
                except Exception as e:
                    print(f"[Dictation] Error: {e}")

        if self.status_cb:
            self.status_cb("✅ Dictation stopped")

    # ── Public API ────────────────────────────────────────────────────────────

    def start_dictation(self):
        if self.active:
            return
        self.active   = True
        self._running = True
        self._thread  = threading.Thread(target=self._dictation_loop, daemon=True)
        self._thread.start()

    def stop_dictation(self):
        self.active   = False
        self._running = False
        print("[Dictation] Session ended — back to command mode.")

    def is_active(self) -> bool:
        return self.active

    def delete_last(self):
        """Delete the last typed chunk."""
        if self._typed_history:
            last = self._typed_history.pop()
            for _ in last:
                pyautogui.press("backspace")


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    d = DictationMode()
    d.start_dictation()
    time.sleep(30)
