# config.py — All settings for Hand Gesture + Voice Controller

# ── Screen & Camera ──────────────────────────────────────────────
SCREEN_WIDTH  = 1920
SCREEN_HEIGHT = 1080
CAMERA_INDEX  = 0        # 0 = default webcam
CAMERA_WIDTH  = 640
CAMERA_HEIGHT = 480

# ── Mouse Sensitivity ────────────────────────────────────────────
MOUSE_SMOOTHING   = 7    # Higher = smoother but laggier (1-10)
MOUSE_SENSITIVITY = 1.8  # Higher value covers more screen with less hand travel
MOUSE_ACCELERATION = 1.35  # >1 boosts movement near center while preserving edge reach
ACTIVE_ZONE_MARGIN_X = 0.18  # Ignore left/right camera margins, map center zone to full screen
ACTIVE_ZONE_MARGIN_Y = 0.12  # Ignore top/bottom camera margins, map center zone to full screen
CLICK_THRESHOLD   = 0.04 # Distance between thumb & index to trigger click
SCROLL_SPEED      = 50   # Pixels per scroll gesture tick

# ── Hand Detection ───────────────────────────────────────────────
MIN_DETECTION_CONFIDENCE = 0.7
MIN_TRACKING_CONFIDENCE  = 0.7
MAX_NUM_HANDS            = 1   # Set to 2 for dual-hand support

# ── Gesture Mappings ─────────────────────────────────────────────
# Each gesture maps to a system action
# Format: gesture_name → action_function_name
GESTURE_MAP = {
    "index_up":         "move_mouse",      # Index finger only → move cursor
    "pinch":            "left_click",      # Thumb + Index pinch → click
    "fist":             "right_click",     # Closed fist → right-click
    "two_fingers_up":   "scroll_up",       # Index + Middle up → scroll up
    "two_fingers_down": "scroll_down",     # Index + Middle down → scroll down
    "open_palm":        "take_screenshot", # All fingers open → screenshot
    "thumb_up":         "volume_up",       # Thumb only up → volume up
    "thumb_down":       "volume_down",     # Thumb only down → volume down
    "peace_sign":       "next_slide",      # Index + Middle spread → next slide
    "three_fingers":    "prev_slide",      # Index+Middle+Ring → prev slide
    "ok_sign":          "double_click",    # Thumb+Index circle → double click
    "pinky_up":         "minimize_window", # Pinky only → minimize
}

# ── Voice Command Mappings ───────────────────────────────────────
# Each phrase triggers a function
VOICE_COMMANDS = {
    # ── PowerPoint ──────────────────────────────────────
    "next slide":           "ppt_next_slide",
    "previous slide":       "ppt_prev_slide",
    "go to slide":          "ppt_goto_slide",       # followed by number
    "start presentation":   "ppt_start",
    "end presentation":     "ppt_end",
    "stop presentation":    "ppt_end",
    "black screen":         "ppt_black_screen",
    "zoom in":              "ppt_zoom_in",
    "zoom out":             "ppt_zoom_out",

    # ── Word ─────────────────────────────────────────────
    "bold":                 "word_bold",
    "italic":               "word_italic",
    "underline":            "word_underline",
    "align left":           "word_align_left",
    "align right":          "word_align_right",
    "center":               "word_center",
    "new paragraph":        "word_new_paragraph",
    "save document":        "word_save",
    "undo":                 "word_undo",
    "redo":                 "word_redo",
    "copy":                 "generic_copy",
    "paste":                "generic_paste",
    "select all":           "generic_select_all",

    # ── System / Global ──────────────────────────────────
    "take screenshot":      "system_screenshot",
    "open browser":         "system_open_browser",
    "close window":         "system_close_window",
    "minimize":             "system_minimize",
    "maximize":             "system_maximize",
    "volume up":            "system_volume_up",
    "volume down":          "system_volume_down",
    "mute":                 "system_mute",
    "lock screen":          "system_lock",
    "open task manager":    "system_task_manager",
    "switch window":        "system_alt_tab",
    "scroll up":            "system_scroll_up",
    "scroll down":          "system_scroll_down",

    # ── Media ─────────────────────────────────────────────
    "play":                 "media_play_pause",
    "pause":                "media_play_pause",
    "next song":            "media_next",
    "previous song":        "media_prev",
    "stop":                 "media_stop",
}

# ── Voice Recognition Settings ───────────────────────────────────
VOICE_LANGUAGE         = "en-US"
VOICE_TIMEOUT          = 5      # Seconds to wait for speech
VOICE_PHRASE_LIMIT     = 5      # Max seconds per phrase
VOICE_ENERGY_THRESHOLD = 300    # Microphone sensitivity (lower = more sensitive)

# ── Visual Overlay ───────────────────────────────────────────────
SHOW_LANDMARKS     = True   # Draw hand skeleton on camera feed
SHOW_FPS           = True   # Show frames-per-second
SHOW_GESTURE_LABEL = True   # Show detected gesture name on screen
OVERLAY_COLOR      = (0, 255, 120)  # BGR green
FONT_SCALE         = 0.7
