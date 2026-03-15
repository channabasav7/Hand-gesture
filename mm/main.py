# main.py — Entry point for Hand Gesture + Voice Controller
# Run: python main.py
#
# Controls:
#   Q        → Quit
#   G        → Toggle gesture control on/off
#   V        → Toggle voice control on/off
#   S        → Show gesture cheat sheet in terminal

import cv2
import sys
from gesture_controller import GestureController
from voice_controller    import VoiceController
from config import *


def print_cheat_sheet():
    print("\n" + "═"*50)
    print("  GESTURE CHEAT SHEET")
    print("═"*50)
    gesture_help = {
        "☝  Index finger up":        "Move mouse cursor",
        "🤏 Pinch (thumb+index)":     "Right click",
        "👌 OK sign":                 "Double click",
        "✊ Closed fist":             "Right click",
        "✌  Two fingers up (close)":  "Scroll up",
        "🤟 Three fingers":           "Scroll down",
        "🖐  Open palm":              "Take screenshot",
        "👍 Thumb up":               "Volume up",
        "👎 Thumb down":             "Volume down",
        "✌  Peace sign (spread)":    "Next slide (PPT)",
        "🤙 Pinky up":               "Minimize window",
    }
    for gesture, action in gesture_help.items():
        print(f"  {gesture:<30} → {action}")
    print("═"*50)
    print("\n  VOICE COMMAND EXAMPLES")
    print("═"*50)
    examples = [
        "next slide / previous slide",
        "start presentation / end presentation",
        "go to slide 5",
        "bold / italic / underline",
        "save document / undo / redo",
        "take screenshot / close window",
        "volume up / volume down / mute",
        "copy / paste / select all",
        "play / pause / next song",
    ]
    for ex in examples:
        print(f"  • {ex}")
    print("═"*50 + "\n")


def main():
    print("\n" + "═"*50)
    print("  Hand Gesture + Voice Controller")
    print("  Press Q to quit, G/V to toggle modes")
    print("═"*50)
    print_cheat_sheet()

    gesture_ctrl = GestureController()
    last_voice_status = ""

    def on_voice_status(text):
        nonlocal last_voice_status
        last_voice_status = text

    voice_ctrl = None
    try:
        voice_ctrl = VoiceController(status_callback=on_voice_status)
        voice_ctrl.start()
    except Exception as e:
        print(f"[Main] Voice controller unavailable: {e}")
        print("[Main] Continuing with gesture-only mode.")

    gesture_enabled = True
    voice_enabled   = voice_ctrl is not None

    print("[Main] Starting main loop. Press Q in camera window to quit.")

    while True:
        # ── Process voice commands from the queue ─────────────────
        if voice_enabled and voice_ctrl is not None:
            voice_ctrl.process_pending()

        # ── Process one camera frame ──────────────────────────────
        if gesture_enabled:
            frame, gesture = gesture_ctrl.process_frame()
            if frame is None:
                print("[Main] Camera read failed. Exiting.")
                break

            # Status overlay
            mode_text = (
                f"[G:ON V:ON]"  if (gesture_enabled and voice_enabled)  else
                f"[G:ON V:OFF]" if gesture_enabled                       else
                f"[G:OFF V:ON]"
            )
            cv2.putText(frame, mode_text, (CAMERA_WIDTH - 170, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, OVERLAY_COLOR, 2)

            if last_voice_status:
                cv2.putText(frame, last_voice_status, (10, CAMERA_HEIGHT - 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)

            cv2.imshow("Hand + Voice Controller — Press Q to quit", frame)

        # ── Keyboard shortcuts ────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("[Main] Quit signal received.")
            break
        elif key == ord('g'):
            gesture_enabled = not gesture_enabled
            print(f"[Main] Gesture control: {'ON' if gesture_enabled else 'OFF'}")
        elif key == ord('v'):
            if voice_ctrl is None:
                print("[Main] Voice controller is unavailable on this system.")
                continue
            voice_enabled = not voice_enabled
            if voice_enabled:
                voice_ctrl.start()
                print("[Main] Voice control: ON")
            else:
                voice_ctrl.stop()
                print("[Main] Voice control: OFF")
        elif key == ord('s'):
            print_cheat_sheet()

    # ── Cleanup ───────────────────────────────────────────────────
    gesture_ctrl.release()
    if voice_ctrl is not None:
        voice_ctrl.stop()
    cv2.destroyAllWindows()
    print("[Main] Stopped. Goodbye!")


if __name__ == "__main__":
    main()
