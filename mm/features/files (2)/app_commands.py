# app_commands.py — Voice Command Actions for PPT, Word & System

import pyautogui
import time
import subprocess
import sys

# Delay between key presses (seconds) to let apps catch up
PRESS_DELAY = 0.05


class AppCommands:

    # ────────────────────────────────────────────────────────────────
    # PowerPoint Commands
    # ────────────────────────────────────────────────────────────────

    def ppt_next_slide(self):
        """Advance to the next slide (works in presentation & edit mode)."""
        pyautogui.press("right")

    def ppt_prev_slide(self):
        """Go back to the previous slide."""
        pyautogui.press("left")

    def ppt_goto_slide(self, slide_number: int):
        """Jump directly to a specific slide number."""
        pyautogui.typewrite(str(slide_number), interval=PRESS_DELAY)
        pyautogui.press("enter")

    def ppt_start(self):
        """Start slideshow from the beginning (F5)."""
        pyautogui.press("f5")

    def ppt_end(self):
        """End the slideshow (Esc)."""
        pyautogui.press("escape")

    def ppt_black_screen(self):
        """Toggle black screen during presentation (B key)."""
        pyautogui.press("b")

    def ppt_zoom_in(self):
        """Zoom in on slide editor."""
        pyautogui.hotkey("ctrl", "+")

    def ppt_zoom_out(self):
        """Zoom out on slide editor."""
        pyautogui.hotkey("ctrl", "-")

    # ────────────────────────────────────────────────────────────────
    # Word / Text Editing Commands
    # ────────────────────────────────────────────────────────────────

    def word_bold(self):
        pyautogui.hotkey("ctrl", "b")

    def word_italic(self):
        pyautogui.hotkey("ctrl", "i")

    def word_underline(self):
        pyautogui.hotkey("ctrl", "u")

    def word_align_left(self):
        pyautogui.hotkey("ctrl", "l")

    def word_align_right(self):
        pyautogui.hotkey("ctrl", "r")

    def word_center(self):
        pyautogui.hotkey("ctrl", "e")

    def word_new_paragraph(self):
        pyautogui.press("enter")
        pyautogui.press("enter")

    def word_save(self):
        pyautogui.hotkey("ctrl", "s")

    def word_undo(self):
        pyautogui.hotkey("ctrl", "z")

    def word_redo(self):
        pyautogui.hotkey("ctrl", "y")

    # ────────────────────────────────────────────────────────────────
    # Generic Editing (works in any app)
    # ────────────────────────────────────────────────────────────────

    def generic_copy(self):
        pyautogui.hotkey("ctrl", "c")

    def generic_paste(self):
        pyautogui.hotkey("ctrl", "v")

    def generic_select_all(self):
        pyautogui.hotkey("ctrl", "a")

    # ────────────────────────────────────────────────────────────────
    # System Commands
    # ────────────────────────────────────────────────────────────────

    def system_screenshot(self):
        """Save a screenshot to desktop."""
        ts   = time.strftime("%Y%m%d_%H%M%S")
        path = f"screenshot_{ts}.png"
        pyautogui.screenshot(path)
        print(f"[Cmd] Screenshot saved: {path}")

    def system_open_browser(self):
        if sys.platform == "win32":
            subprocess.Popen(["start", "chrome"], shell=True)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-a", "Google Chrome"])
        else:
            subprocess.Popen(["xdg-open", "https://google.com"])

    def system_close_window(self):
        pyautogui.hotkey("alt", "f4")

    def system_minimize(self):
        pyautogui.hotkey("win", "down")

    def system_maximize(self):
        pyautogui.hotkey("win", "up")

    def system_volume_up(self):
        for _ in range(3):
            pyautogui.press("volumeup")

    def system_volume_down(self):
        for _ in range(3):
            pyautogui.press("volumedown")

    def system_mute(self):
        pyautogui.press("volumemute")

    def system_lock(self):
        pyautogui.hotkey("win", "l")

    def system_task_manager(self):
        pyautogui.hotkey("ctrl", "shift", "esc")

    def system_alt_tab(self):
        pyautogui.hotkey("alt", "tab")

    def system_scroll_up(self):
        pyautogui.scroll(300)

    def system_scroll_down(self):
        pyautogui.scroll(-300)

    # ────────────────────────────────────────────────────────────────
    # Media Controls
    # ────────────────────────────────────────────────────────────────

    def media_play_pause(self):
        pyautogui.press("playpause")

    def media_next(self):
        pyautogui.press("nexttrack")

    def media_prev(self):
        pyautogui.press("prevtrack")

    def media_stop(self):
        pyautogui.press("stop")
