# app_commands_extended.py — Extended App Commands
# Extends the original app_commands.py with:
#   - Browser commands (Feature #9 browser profile)
#   - Excel commands
#   - Zoom / Teams / Meet commands
#   - System zone commands

import pyautogui
import subprocess
import time


class ExtendedCommands:
    """Mixin — add to AppCommands or use standalone."""

    # ── Browser ───────────────────────────────────────────────────────────────
    def browser_new_tab(self):       pyautogui.hotkey("ctrl", "t")
    def browser_close_tab(self):     pyautogui.hotkey("ctrl", "w")
    def browser_reopen_tab(self):    pyautogui.hotkey("ctrl", "shift", "t")
    def browser_back(self):          pyautogui.hotkey("alt", "left")
    def browser_forward(self):       pyautogui.hotkey("alt", "right")
    def browser_refresh(self):       pyautogui.hotkey("ctrl", "r")
    def browser_address_bar(self):   pyautogui.hotkey("ctrl", "l")
    def browser_find(self):          pyautogui.hotkey("ctrl", "f")
    def browser_bookmark(self):      pyautogui.hotkey("ctrl", "d")
    def browser_history(self):       pyautogui.hotkey("ctrl", "h")
    def browser_downloads(self):     pyautogui.hotkey("ctrl", "j")
    def browser_zoom_in(self):       pyautogui.hotkey("ctrl", "+")
    def browser_zoom_out(self):      pyautogui.hotkey("ctrl", "-")
    def browser_zoom_reset(self):    pyautogui.hotkey("ctrl", "0")
    def browser_next_tab(self):      pyautogui.hotkey("ctrl", "tab")
    def browser_prev_tab(self):      pyautogui.hotkey("ctrl", "shift", "tab")
    def browser_incognito(self):     pyautogui.hotkey("ctrl", "shift", "n")
    def browser_reader_mode(self):   pyautogui.hotkey("f9")

    # ── Excel ─────────────────────────────────────────────────────────────────
    def excel_new_sheet(self):       pyautogui.hotkey("shift", "f11")
    def excel_save(self):            pyautogui.hotkey("ctrl", "s")
    def excel_find(self):            pyautogui.hotkey("ctrl", "f")
    def excel_formula_bar(self):     pyautogui.press("f2")
    def excel_sum(self):
        pyautogui.hotkey("alt", "=")
    def excel_autofit(self):
        pyautogui.hotkey("alt", "h", "o", "i")
    def excel_bold(self):            pyautogui.hotkey("ctrl", "b")
    def excel_new_row(self):
        pyautogui.hotkey("ctrl", "shift", "+")
    def excel_delete_row(self):
        pyautogui.hotkey("ctrl", "-")
    def excel_freeze_panes(self):
        pyautogui.hotkey("alt", "w", "f", "f")

    # ── Zoom ──────────────────────────────────────────────────────────────────
    def zoom_mute(self):             pyautogui.hotkey("alt", "a")
    def zoom_video(self):            pyautogui.hotkey("alt", "v")
    def zoom_share_screen(self):     pyautogui.hotkey("alt", "s")
    def zoom_raise_hand(self):       pyautogui.hotkey("alt", "y")
    def zoom_chat(self):             pyautogui.hotkey("alt", "h")
    def zoom_participants(self):     pyautogui.hotkey("alt", "u")
    def zoom_end_meeting(self):      pyautogui.hotkey("alt", "q")

    # ── Microsoft Teams ───────────────────────────────────────────────────────
    def teams_mute(self):            pyautogui.hotkey("ctrl", "shift", "m")
    def teams_video(self):           pyautogui.hotkey("ctrl", "shift", "o")
    def teams_share(self):           pyautogui.hotkey("ctrl", "shift", "e")
    def teams_raise_hand(self):      pyautogui.hotkey("ctrl", "shift", "k")
    def teams_chat(self):            pyautogui.hotkey("ctrl", "shift", "i")

    # ── Google Meet ───────────────────────────────────────────────────────────
    def meet_mute(self):             pyautogui.hotkey("ctrl", "d")
    def meet_video(self):            pyautogui.hotkey("ctrl", "e")
    def meet_hand(self):             pyautogui.hotkey("ctrl", "shift", "h")
    def meet_chat(self):             pyautogui.hotkey("ctrl", "shift", "c")

    # ── VS Code ───────────────────────────────────────────────────────────────
    def vscode_terminal(self):       pyautogui.hotkey("ctrl", "`")
    def vscode_command_palette(self):pyautogui.hotkey("ctrl", "shift", "p")
    def vscode_format(self):         pyautogui.hotkey("shift", "alt", "f")
    def vscode_find(self):           pyautogui.hotkey("ctrl", "f")
    def vscode_replace(self):        pyautogui.hotkey("ctrl", "h")
    def vscode_split_editor(self):   pyautogui.hotkey("ctrl", "\\")
    def vscode_comment(self):        pyautogui.hotkey("ctrl", "/")
    def vscode_save(self):           pyautogui.hotkey("ctrl", "s")
    def vscode_run(self):            pyautogui.press("f5")

    # ── System zones ─────────────────────────────────────────────────────────
    def system_virtual_desktop_new(self):    pyautogui.hotkey("win", "ctrl", "d")
    def system_virtual_desktop_next(self):   pyautogui.hotkey("win", "ctrl", "right")
    def system_virtual_desktop_prev(self):   pyautogui.hotkey("win", "ctrl", "left")
    def system_virtual_desktop_close(self):  pyautogui.hotkey("win", "ctrl", "f4")
    def system_snap_left(self):              pyautogui.hotkey("win", "left")
    def system_snap_right(self):             pyautogui.hotkey("win", "right")
    def system_show_desktop(self):           pyautogui.hotkey("win", "d")
    def system_open_settings(self):          pyautogui.hotkey("win", "i")
    def system_open_files(self):             pyautogui.hotkey("win", "e")
    def system_notifications(self):          pyautogui.hotkey("win", "n")
    def system_quick_settings(self):         pyautogui.hotkey("win", "a")
    def system_clipboard(self):              pyautogui.hotkey("win", "v")
    def system_emoji(self):                  pyautogui.hotkey("win", ".")
    def system_run(self):                    pyautogui.hotkey("win", "r")
    def system_search(self):                 pyautogui.hotkey("win", "s")
