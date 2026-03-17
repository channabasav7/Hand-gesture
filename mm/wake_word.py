# wake_word.py — Feature #6: Wake Word Detection
#
# Listens for "Hey Controller" (or any custom wake word) before accepting commands.
# Uses Picovoice Porcupine (free tier — no API key needed for built-in keywords).
#
# Built-in keywords include: "hey google", "alexa", "computer", "jarvis",
# "hey siri", "ok google", "porcupine", "bumblebee", "grasshopper", "picovoice"
#
# For a CUSTOM wake phrase, sign up free at https://console.picovoice.ai/
# and download a .ppn model file.

import pvporcupine
import pyaudio
import struct
import threading
import time


class WakeWordDetector:
    """
    Runs in a background thread and sets self.activated = True
    whenever the wake word is heard.
    After activation, it resets after `reset_after` seconds
    if no command was issued.
    """

    # Best built-in keyword for a controller app
    DEFAULT_KEYWORD = "computer"   # Say "Computer" to activate
    RESET_AFTER     = 8            # Seconds before deactivating again

    def __init__(self, keyword: str = DEFAULT_KEYWORD,
                 ppn_path: str = None,
                 access_key: str = None,
                 on_activate=None):
        """
        keyword    : one of porcupine's built-in keywords (string)
        ppn_path   : path to custom .ppn model file (overrides keyword)
        access_key : Picovoice access key (free at console.picovoice.ai)
                     Leave None to try without key (limited to porcupine keyword only)
        on_activate: optional callback fn() called on each activation
        """
        self.keyword     = keyword
        self.ppn_path    = ppn_path
        self.access_key  = access_key or "FREE"   # placeholder
        self.on_activate = on_activate

        self.activated       = False
        self.last_activation = 0
        self.running         = False
        self._thread         = None

        self._init_porcupine()

    def _init_porcupine(self):
        try:
            if self.ppn_path:
                self.porcupine = pvporcupine.create(
                    access_key=self.access_key,
                    keyword_paths=[self.ppn_path],
                )
            else:
                self.porcupine = pvporcupine.create(
                    access_key=self.access_key,
                    keywords=[self.keyword],
                )
            self.pa         = pyaudio.PyAudio()
            self.stream     = self.pa.open(
                rate=self.porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.porcupine.frame_length,
            )
            self._available = True
            print(f"[WakeWord] Ready — say '{self.keyword.upper()}' to activate.")
        except Exception as e:
            print(f"[WakeWord] Could not init Porcupine: {e}")
            print("[WakeWord] Running in ALWAYS-ON mode (no wake word required).")
            self._available = False
            self.activated  = True   # Always active as fallback

    # ── Background listen loop ────────────────────────────────────────────────

    def _listen_loop(self):
        while self.running:
            try:
                pcm    = self.stream.read(self.porcupine.frame_length,
                                          exception_on_overflow=False)
                pcm    = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
                result = self.porcupine.process(pcm)
                if result >= 0:
                    self.activated       = True
                    self.last_activation = time.time()
                    print(f"\n[WakeWord] ACTIVATED — listening for command...")
                    if self.on_activate:
                        self.on_activate()
            except Exception:
                pass

            # Auto-reset after timeout
            if (self.activated and
                    time.time() - self.last_activation > self.RESET_AFTER):
                self.activated = False

    # ── Public API ────────────────────────────────────────────────────────────

    def start(self):
        if not self._available:
            return
        self.running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False
        if self._available:
            try:
                self.stream.close()
                self.pa.terminate()
                self.porcupine.delete()
            except Exception:
                pass

    def is_active(self) -> bool:
        """Returns True if wake word was recently heard (or always-on mode)."""
        return self.activated

    def reset(self):
        """Manually deactivate after a command is processed."""
        self.activated = False


# ── Standalone test ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    def on_wake():
        print("  >>> Wake word heard! Ready for command.")

    detector = WakeWordDetector(keyword="computer", on_activate=on_wake)
    detector.start()
    print("Listening for wake word. Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        detector.stop()
