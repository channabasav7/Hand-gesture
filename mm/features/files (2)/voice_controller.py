# voice_controller.py — Continuous Speech Recognition & Command Dispatch

import speech_recognition as sr
import threading
import queue
import time
from config import *
from app_commands import AppCommands


class VoiceController:
    def __init__(self, status_callback=None):
        """
        status_callback: optional fn(str) to update a UI label with
        the last-heard command.
        """
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold    = VOICE_ENERGY_THRESHOLD
        self.recognizer.dynamic_energy_threshold = True
        self.microphone = sr.Microphone()

        self.app_commands  = AppCommands()
        self.command_queue = queue.Queue()
        self.running       = False
        self.status_cb     = status_callback

        # Calibrate to ambient noise once at start
        print("[Voice] Calibrating microphone to ambient noise...")
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
        print("[Voice] Microphone ready.")

    # ── Listener thread ──────────────────────────────────────────────────────

    def _listen_loop(self):
        """
        Background thread: continuously listen and push recognised
        text onto self.command_queue.
        """
        with self.microphone as source:
            while self.running:
                try:
                    audio = self.recognizer.listen(
                        source,
                        timeout=VOICE_TIMEOUT,
                        phrase_time_limit=VOICE_PHRASE_LIMIT,
                    )
                    text = self.recognizer.recognize_google(
                        audio, language=VOICE_LANGUAGE
                    ).lower().strip()
                    print(f"[Voice] Heard: '{text}'")
                    self.command_queue.put(text)
                except sr.WaitTimeoutError:
                    pass   # No speech, keep looping
                except sr.UnknownValueError:
                    pass   # Couldn't understand audio
                except sr.RequestError as e:
                    print(f"[Voice] API error: {e}")
                    time.sleep(2)

    # ── Command dispatcher ───────────────────────────────────────────────────

    def _match_command(self, text):
        """
        Find the best matching command from VOICE_COMMANDS.
        Returns the function name string or None.
        Handles partial matches (e.g. 'go to slide 5' matches 'go to slide').
        """
        best_match  = None
        best_length = 0
        for phrase, fn_name in VOICE_COMMANDS.items():
            if phrase in text and len(phrase) > best_length:
                best_match  = fn_name
                best_length = len(phrase)
                # If command needs a number, extract it
                if fn_name == "ppt_goto_slide":
                    words = text.split()
                    for w in words:
                        if w.isdigit():
                            return fn_name, int(w)
        return best_match, None

    def dispatch(self, text):
        """Execute the command matching the recognised text."""
        fn_name, arg = self._match_command(text)
        if not fn_name:
            print(f"[Voice] No command matched for: '{text}'")
            return

        print(f"[Voice] Executing: {fn_name}({arg if arg else ''})")
        if self.status_cb:
            self.status_cb(f"⌨ {fn_name}")

        fn = getattr(self.app_commands, fn_name, None)
        if fn is None:
            print(f"[Voice] Unknown function: {fn_name}")
            return

        if arg is not None:
            fn(arg)
        else:
            fn()

    # ── Public API ───────────────────────────────────────────────────────────

    def start(self):
        """Launch background listening thread."""
        self.running = True
        self.thread  = threading.Thread(target=self._listen_loop, daemon=True)
        self.thread.start()
        print("[Voice] Listener started in background.")

    def stop(self):
        self.running = False

    def process_pending(self):
        """
        Call this from the main loop to drain and dispatch queued commands.
        Non-blocking.
        """
        while not self.command_queue.empty():
            text = self.command_queue.get_nowait()
            self.dispatch(text)
