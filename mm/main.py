# main.py — Hand Gesture + Voice Controller (Full Version)
# Integrates ALL features:
#   - Hand gesture mouse control      (gesture_controller.py)
#   - Voice commands + NLP matching   (voice_controller.py + nlp_matcher.py)
#   - Wake word detection             (wake_word.py)
#   - Dictation mode                  (dictation_mode.py)
#   - Profile auto-switching          (profile_manager.py)
#   - Gesture macros                  (gesture_macro.py)
#   - Custom gesture ML classifier    (custom_gesture_trainer.py)
#   - Fatigue / emotion detection     (fatigue_detector.py)
#   - TTS audio feedback              (tts_feedback.py)
#   - NLP intent matching             (nlp_matcher.py)
#   - Dynamic (motion) gestures       (dynamic_gestures.py)
#   - Virtual keyboard                (virtual_keyboard.py)
#   - Drawing overlay                 (drawing_overlay.py)
#   - GUI dashboard                   (dashboard_gui.py)
#
# Run modes:
#   python main.py              -> headless (camera window only)
#   python main.py --gui        -> full PyQt5 dashboard
#   python main.py --train      -> train custom gestures

import cv2
import sys
import time
import argparse
import threading

from config import *
from gesture_controller    import GestureController
from voice_controller      import VoiceController
from profile_manager       import ProfileManager
from tts_feedback          import TextToSpeech, GESTURE_PHRASES
from gesture_macro         import MacroEngine
from dynamic_gestures      import DynamicGestureDetector
from virtual_keyboard      import VirtualKeyboard
from nlp_matcher           import NLPMatcher
from app_commands          import AppCommands
from app_commands_extended import ExtendedCommands

# Optional modules — loaded with graceful fallback
try:
    from wake_word import WakeWordDetector
    WAKE_WORD_ENABLED = True
except ImportError:
    WAKE_WORD_ENABLED = False

try:
    from dictation_mode import DictationMode
    DICTATION_ENABLED = True
except ImportError:
    DICTATION_ENABLED = False

try:
    from fatigue_detector import FatigueDetector
    FATIGUE_ENABLED = True
except ImportError:
    FATIGUE_ENABLED = False

try:
    from drawing_overlay import DrawingOverlay
    DRAWING_ENABLED = True
except ImportError:
    DRAWING_ENABLED = False

try:
    from custom_gesture_trainer import CustomGestureClassifier
    CUSTOM_GESTURE_ENABLED = True
except ImportError:
    CUSTOM_GESTURE_ENABLED = False

try:
    from dashboard_gui import DashboardGUI, signals as gui_signals
    GUI_AVAILABLE = True
except ImportError:
    GUI_AVAILABLE = False
    class gui_signals:
        frame_ready      = type("S", (), {"emit": staticmethod(lambda *a: None)})()
        log_message      = type("S", (), {"emit": staticmethod(lambda *a: None)})()
        gesture_detected = type("S", (), {"emit": staticmethod(lambda *a: None)})()
        voice_detected   = type("S", (), {"emit": staticmethod(lambda *a: None)})()
        profile_changed  = type("S", (), {"emit": staticmethod(lambda *a: None)})()
        status_update    = type("S", (), {"emit": staticmethod(lambda *a: None)})()


class MainController:
    def __init__(self, args):
        self.args    = args
        self.running = False

        print("\n" + "="*60)
        print("  Hand & Voice Controller — Full Edition")
        print("="*60)

        # Core modules
        self.tts      = TextToSpeech(enabled=True)
        self.profiles = ProfileManager()
        self.gestures = GestureController()
        self.macros   = MacroEngine(tts=self.tts)
        self.dynamic  = DynamicGestureDetector(tts=self.tts)
        self.vkb      = VirtualKeyboard(CAMERA_WIDTH, CAMERA_HEIGHT)
        self.nlp      = NLPMatcher()
        self.app_cmds = AppCommands()
        self.ext_cmds = ExtendedCommands()

        # Voice controller
        self.voice = None
        try:
            self.voice = VoiceController(
                status_callback=lambda t: gui_signals.voice_detected.emit(t)
            )
            self.voice.dispatch = self._dispatch_voice
        except Exception as e:
            print(f"[Main] Voice controller unavailable: {e}")

        # Optional modules
        self.wake_word = (WakeWordDetector(
            on_activate=lambda: self.tts.say("Ready"))
            if WAKE_WORD_ENABLED else None)
        self.dictation = (DictationMode(tts=self.tts)
            if DICTATION_ENABLED else None)
        self.fatigue   = (FatigueDetector(
            tts=self.tts,
            status_callback=lambda s: gui_signals.status_update.emit(s))
            if FATIGUE_ENABLED else None)
        self.drawing   = (DrawingOverlay(SCREEN_WIDTH, SCREEN_HEIGHT)
            if DRAWING_ENABLED else None)
        self.custom_gc = (CustomGestureClassifier()
            if CUSTOM_GESTURE_ENABLED else None)

        # Feature flags
        self.gesture_on = True
        self.voice_on   = self.voice is not None
        self.fatigue_on = False
        self.drawing_on = False
        self.vkb_on     = False

        # State
        self.prev_gesture     = None
        self.last_tts_gesture = None
        self.last_tts_time    = 0
        self.profile_check_t  = 0

    # ── Voice dispatch with NLP + macros + special modes ─────────────────────

    def _dispatch_voice(self, text: str):
        text = text.lower().strip()
        print(f"[Voice] Dispatching: '{text}'")

        # 1. Macro check
        if self.macros.try_voice_macro(text):
            return

        # 2. Dictation toggle
        if self.dictation:
            if "start dictation" in text:
                self.dictation.start_dictation()
                self.tts.say("Dictation started"); return
            if self.dictation.is_active():
                if "stop dictation" not in text:
                    return  # Dictation handles its own loop

        # 3. Drawing commands
        if self.drawing:
            if "start drawing" in text:
                self.drawing.activate()
                self.drawing_on = True
                self.tts.say("Drawing on"); return
            if "stop drawing" in text:
                self.drawing.deactivate()
                self.drawing_on = False
                self.tts.say("Drawing off"); return
            if "clear drawing" in text:
                self.drawing.clear(); return
            for col in ["red","blue","green","yellow","white","orange","pink"]:
                if col in text and ("pen" in text or "draw" in text):
                    self.drawing.set_color(col); return

        # 4. Profile switching
        for pname in self.profiles.list_profiles():
            if f"switch to {pname}" in text or (pname in text and "mode" in text):
                self.profiles.switch_profile(pname, manual=True)
                self.tts.say(f"{pname} mode")
                gui_signals.profile_changed.emit(pname)
                return

        # 5. Virtual keyboard
        if "open keyboard" in text or "virtual keyboard" in text:
            self.vkb_on = True
            self.vkb.toggle(); return

        # 6. NLP match
        fn_name, arg = self.nlp.match(text)
        if fn_name:
            fn = getattr(self.app_cmds, fn_name, None) or \
                 getattr(self.ext_cmds,  fn_name, None)
            if fn:
                gui_signals.voice_detected.emit(text[:25])
                fn(arg) if arg is not None else fn()
                return

        print(f"[Voice] No match for: '{text}'")

    # ── Per-frame processing ──────────────────────────────────────────────────

    def _process_frame(self):
        if not self.gesture_on:
            return None, None

        frame, gesture = self.gestures.process_frame()
        if frame is None:
            return None, None

        now = time.time()

        # Auto profile switch every 3s
        if now - self.profile_check_t > 3:
            self.profiles.auto_detect_profile()
            self.profile_check_t = now

        # Dynamic gestures — track index tip movement
        if gesture == "index_up":
            import numpy as np
            nx = self.gestures.smooth_x / SCREEN_WIDTH
            ny = self.gestures.smooth_y / SCREEN_HEIGHT
            dg = self.dynamic.update(nx, ny)
            if dg:
                gui_signals.gesture_detected.emit(dg)

        # Virtual keyboard
        if self.vkb_on and self.vkb.active:
            ix = int(self.gestures.smooth_x * CAMERA_WIDTH  / SCREEN_WIDTH)
            iy = int(self.gestures.smooth_y * CAMERA_HEIGHT / SCREEN_HEIGHT)
            frame = self.vkb.update(frame, ix, iy, gesture == "pinch")

        # Drawing overlay
        if self.drawing_on and self.drawing and self.drawing.active:
            if gesture == "index_up":
                ix = int(self.gestures.smooth_x * CAMERA_WIDTH  / SCREEN_WIDTH)
                iy = int(self.gestures.smooth_y * CAMERA_HEIGHT / SCREEN_HEIGHT)
                self.drawing.add_point(ix, iy)

        # Gesture macro hold
        if gesture:
            self.macros.update_gesture_hold(gesture)
            if (gesture != self.last_tts_gesture or now - self.last_tts_time > 2.0):
                phrase = GESTURE_PHRASES.get(gesture)
                if phrase:
                    self.tts.say(phrase)
                self.last_tts_gesture = gesture
                self.last_tts_time    = now
            gui_signals.gesture_detected.emit(gesture)
        else:
            if self.prev_gesture:
                self.macros.reset_gesture(self.prev_gesture)

        self.prev_gesture = gesture

        # Fatigue detection
        if self.fatigue_on and self.fatigue:
            info  = self.fatigue.process(frame)
            frame = self.fatigue.draw_overlay(frame, info)

        # Custom gesture classifier overlay
        if self.custom_gc and self.custom_gc.is_available():
            pass  # Results are overlaid by gesture_controller

        return frame, gesture

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run_headless(self):
        self.running = True
        if self.voice:
            self.voice.start()
        if self.wake_word:
            self.wake_word.start()
        if self.drawing:
            self.drawing.start()

        self.tts.say("Controller started")
        print("[Main] Running. Keys: Q=quit  G=gesture  V=voice  "
              "F=fatigue  D=drawing  K=keyboard  Z=zones  S=help")

        while self.running:
            # Voice commands
            if self.voice_on and self.voice:
                self.voice.process_pending()

            # Camera frame
            frame, gesture = self._process_frame()

            if frame is not None:
                # Mode bar
                mode = (f"G:{'ON' if self.gesture_on else 'OFF'} "
                        f"V:{'ON' if self.voice_on else 'OFF'} "
                        f"P:{self.profiles.active_profile_name[:8]}")
                cv2.putText(frame, mode, (CAMERA_WIDTH - 220, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, OVERLAY_COLOR, 2)

                cv2.imshow("Hand & Voice Controller  [Q=quit]", frame)

                # Send to GUI dashboard if running
                try:
                    gui_signals.frame_ready.emit(frame)
                except Exception:
                    pass

            key = cv2.waitKey(1) & 0xFF
            if   key == ord('q'): break
            elif key == ord('g'):
                self.gesture_on = not self.gesture_on
            elif key == ord('v'):
                if not self.voice:
                    print("[Main] Voice controller is unavailable on this system.")
                    continue
                self.voice_on = not self.voice_on
                if self.voice_on: self.voice.start()
                else:             self.voice.stop()
            elif key == ord('f'):
                self.fatigue_on = not self.fatigue_on
                print(f"[Main] Fatigue: {'ON' if self.fatigue_on else 'OFF'}")
            elif key == ord('d'):
                self.drawing_on = not self.drawing_on
                if self.drawing:
                    if self.drawing_on: self.drawing.activate()
                    else:               self.drawing.deactivate()
            elif key == ord('k'):
                self.vkb_on = True
                self.vkb.toggle()
            elif key == ord('z'):
                self.gestures.toggle_zone_mode()
            elif key == ord('s'):
                self._print_help()

        self._shutdown()

    def _shutdown(self):
        print("\n[Main] Shutting down...")
        self.gestures.release()
        if self.voice:
            self.voice.stop()
        if self.wake_word: self.wake_word.stop()
        if self.drawing:   self.drawing.stop()
        if self.fatigue:   self.fatigue.release()
        self.tts.say("Goodbye")
        time.sleep(0.5)
        self.tts.stop()
        cv2.destroyAllWindows()
        print("[Main] Goodbye!")

    def _print_help(self):
        print("\n" + "="*60)
        print("  FULL FEATURE CHEAT SHEET")
        print("="*60)
        lines = [
            "GESTURES:  Index=move  Pinch=click  Fist=right-click",
            "           2fingers=scroll-up  3fingers=scroll-down",
            "           OpenPalm=screenshot  ThumbUp/Down=volume",
            "           Peace=next-slide  Pinky=minimize",
            "DYNAMIC:   Swipe L/R=browser back/fwd  Swipe U/D=max/min",
            "           Circle CW=start-menu  CCW=close  Shake=undo",
            "VOICE:     'next slide' 'bold' 'save' 'undo' 'volume up'",
            "           'start dictation' 'start drawing'",
            "           'presentation mode' 'browser mode'",
            "           'open keyboard' 'take screenshot'",
            "KEYBOARD:  Q=quit  G=gesture  V=voice  F=fatigue",
            "           D=drawing  K=virtual-keyboard  Z=zones  S=this help",
        ]
        for l in lines:
            print(f"  {l}")
        print("="*60 + "\n")


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gui",   action="store_true", help="Launch GUI dashboard")
    parser.add_argument("--train", action="store_true", help="Train custom gestures")
    args = parser.parse_args()

    if args.train:
        from custom_gesture_trainer import GestureTrainer
        GestureTrainer().collect_data()
        return

    controller = MainController(args)

    if args.gui and GUI_AVAILABLE:
        t = threading.Thread(target=controller.run_headless, daemon=True)
        t.start()
        DashboardGUI.run(controller)
    else:
        controller.run_headless()


if __name__ == "__main__":
    main()
