# Hand Gesture + Voice Controller

Control your entire PC with hand gestures and voice commands — no mouse, no keyboard needed.

---

## Quick Start

```powershell
# 1) From workspace root, create env and install deps
py -3.11 -m venv .venv311
Set-Location .\mm
..\.venv311\Scripts\python.exe -m pip install --upgrade pip
..\.venv311\Scripts\python.exe -m pip install -r requirements.txt

# 2) Launch
..\.venv311\Scripts\python.exe .\main.py
..\.venv311\Scripts\python.exe .\main.py --gui
..\.venv311\Scripts\python.exe .\main.py --train
```

---

## Features

| # | Feature | File | Status |
|---|---------|------|--------|
| 1 | Two-hand gestures | `two_hand_gestures.py` | ✅ |
| 2 | Custom gesture recording | `custom_gesture_trainer.py` | ✅ |
| 3 | Zone-based gestures | `zone_controller.py` | ✅ |
| 4 | Dynamic / swipe gestures | `dynamic_gestures.py` | ✅ |
| 5 | Offline voice (Whisper) | `voice_controller.py` | ✅ |
| 6 | Wake word detection | `wake_word.py` | ✅ |
| 7 | Dictation mode | `dictation_mode.py` | ✅ |
| 8 | Multi-language support | `multi_language.py` | ✅ |
| 9 | App-aware profiles | `profile_manager.py` | ✅ |
| 10 | Virtual keyboard | `virtual_keyboard.py` | ✅ |
| 11 | Screen drawing overlay | `drawing_overlay.py` | ✅ |
| 12 | GUI dashboard | `dashboard_gui.py` | ✅ |
| 13 | System tray | `dashboard_gui.py` | ✅ |
| 14 | On-screen gesture guide | `zone_controller.py` | ✅ |
| 15 | Custom gesture ML | `custom_gesture_trainer.py` | ✅ |
| 16 | Fatigue/emotion detection | `fatigue_detector.py` | ✅ |
| 17 | NLP intent matching | `nlp_matcher.py` | ✅ |
| 18 | Accessibility mode | `accessibility.py` | ✅ |
| 19 | Profile system | `profile_manager.py` | ✅ |
| 20 | Gesture macros | `gesture_macro.py` | ✅ |

---

## Gesture Reference

### Static Gestures
| Gesture | Default Action |
|---------|---------------|
| ☝ Index finger up | Move mouse cursor |
| 🤏 Pinch (thumb + index) | Left click |
| 👌 OK sign | Double click |
| ✊ Closed fist | Right click |
| ✌ Two fingers (close) | Scroll up |
| 🤟 Three fingers | Scroll down |
| 🖐 Open palm | Screenshot |
| 👍 Thumb up | Volume up |
| 👎 Thumb down | Volume down |
| ✌ Peace sign (spread) | Next slide |
| 🤙 Pinky only | Minimize window |

### Dynamic (Motion) Gestures
| Motion | Action |
|--------|--------|
| Swipe left | Browser back |
| Swipe right | Browser forward |
| Swipe up | Maximize window |
| Swipe down | Minimize window |
| Circle clockwise | Open Start menu |
| Circle counter-clockwise | Close window |
| Hand shake | Undo (Ctrl+Z) |

### Two-Hand Gestures
| Gesture | Action |
|---------|--------|
| Both palms open | Lock screen |
| Spread both hands | Zoom in |
| Bring hands together | Zoom out |
| Left fist + right pinch | Copy |
| Left fist + right fist | Paste |

---

## Voice Commands

### PowerPoint
```
"next slide"         "previous slide"      "start presentation"
"end presentation"   "go to slide 5"       "black screen"
"zoom in"            "zoom out"
```

### Word / Editing
```
"bold"   "italic"   "underline"   "align left"   "center"
"save document"   "undo"   "redo"   "new paragraph"
"copy"   "paste"   "select all"
```

### System
```
"take screenshot"    "close window"    "minimize"    "maximize"
"volume up"          "volume down"     "mute"        "lock screen"
"open browser"       "switch window"   "open task manager"
```

### Special Modes
```
"start dictation"       → Type everything you say into any app
"stop dictation"        → Return to command mode
"start drawing"         → Draw on screen with your finger
"stop drawing"          → Stop drawing
"clear drawing"         → Erase all strokes
"red pen" / "blue pen"  → Change drawing color
"open keyboard"         → Virtual finger keyboard
"presentation mode"     → Switch to PPT profile
"browser mode"          → Switch to browser profile
"writing mode"          → Switch to Word profile
"switch to Hindi"       → Switch voice language
```

---

## Profiles (Auto-Detected by Active Window)

| Profile | Activates When | Optimised For |
|---------|---------------|---------------|
| `default` | Any app | General mouse + scroll |
| `presentation` | PowerPoint open | Slide navigation |
| `writing` | Word / Notepad | Formatting shortcuts |
| `browser` | Chrome / Firefox | Tab management |
| `gaming` | Steam / VLC | Media + fast response |

---

## Camera Zones (Optional Feature)

When zone mode is ON (press `Z`), the camera divides into 5 zones:

```
┌─────────────── MEDIA ────────────────┐
│        (play/pause/next/volume)       │
├─ SHORTCUTS ──┬──── MOUSE ──┬─ SLIDES ┤
│ copy/paste/  │  cursor +   │ next/   │
│ bold/undo    │  click      │ prev    │
├──────────── SYSTEM ──────────────────┤
│     (minimize/close/screenshot)       │
└──────────────────────────────────────┘
```

---

## Train Custom Gestures

```powershell
..\.venv311\Scripts\python.exe .\main.py --train
```

1. Type a gesture name (e.g. `wave`, `peace_rotated`)
2. Hold your gesture and press **SPACE** to capture 60 samples
3. Repeat for each gesture
4. Press **S** to save and train the model
5. Custom gestures are detected automatically in the main controller

---

## Keyboard Shortcuts (Camera Window)

| Key | Action |
|-----|--------|
| Q | Quit |
| G | Toggle gesture control |
| V | Toggle voice control |
| F | Toggle fatigue detection |
| D | Toggle drawing overlay |
| K | Toggle virtual keyboard |
| Z | Toggle zone mode |
| S | Print cheat sheet |

---

## Project Structure

```
hand_voice_controller/
├── main.py                    # Entry point — wires everything
├── setup.py                   # One-time installation script
├── config.py                  # All settings
├── gesture_controller.py      # MediaPipe hand tracking + mouse
├── voice_controller.py        # Speech recognition + dispatch
├── app_commands.py            # PPT, Word, system commands
├── app_commands_extended.py   # Browser, Zoom, Excel, VS Code
├── profile_manager.py         # Per-app gesture profiles
├── dynamic_gestures.py        # Swipe, circle, shake detection
├── two_hand_gestures.py       # Dual-hand gesture support
├── zone_controller.py         # Camera zone system
├── virtual_keyboard.py        # On-screen finger keyboard
├── drawing_overlay.py         # Screen annotation tool
├── gesture_macro.py           # Multi-step gesture macros
├── custom_gesture_trainer.py  # ML gesture recorder + trainer
├── fatigue_detector.py        # Eye/face fatigue detection
├── wake_word.py               # Wake word activation
├── dictation_mode.py          # Voice-to-text typing
├── nlp_matcher.py             # Fuzzy NLP command matching
├── multi_language.py          # Multi-language voice support
├── tts_feedback.py            # Audio feedback (TTS)
├── accessibility.py           # High-contrast + motor modes
├── dashboard_gui.py           # PyQt5 GUI dashboard
├── logger.py                  # Session logging + analytics
├── requirements.txt           # All dependencies
├── profiles/                  # Custom profile JSON files
├── gestures/                  # Gesture training data
├── macros/                    # Custom macro definitions
├── models/                    # Trained gesture models
└── logs/                      # Session logs
```

---

## Troubleshooting

**PyAudio fails on Windows**
```powershell
..\.venv311\Scripts\python.exe -m pip install pipwin
..\.venv311\Scripts\python.exe -m pipwin install pyaudio
```

**Voice not working (no internet)**
```powershell
..\.venv311\Scripts\python.exe -m pip install openai-whisper
```
Then set `use_whisper=True` in `voice_controller.py`.

**Cursor jittery**
Increase `MOUSE_SMOOTHING` in `config.py` (try 10–15).

**Wrong hand orientation (left hand)**
Change the thumb check in `gesture_controller.py` line `thumb_up = lm[THUMB_TIP].x < lm[THUMB_IP].x`
to use `>` instead of `<`.

**spaCy model missing**
```powershell
..\.venv311\Scripts\python.exe -m spacy download en_core_web_sm
```

**Porcupine wake word fails**
Get a free access key at https://console.picovoice.ai and set it in `wake_word.py`.
