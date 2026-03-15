# Hand Gesture + Voice Controller

A desktop controller that combines webcam hand gestures and voice commands to automate mouse, keyboard, presentation, and system actions.

## Features

- Hand gesture control for cursor, click, scroll, volume, screenshot, and slide navigation
- Voice command control for PowerPoint, Word, media, and system shortcuts
- Live webcam overlay with FPS and detected gesture labels
- Toggle gesture and voice modes at runtime

## Project Structure

- `main.py` - app entry point and runtime loop
- `gesture_controller.py` - hand tracking, gesture detection, gesture actions
- `voice_controller.py` - speech recognition and command dispatch
- `app_commands.py` - app/system action implementations
- `config.py` - all tunable settings and command mappings
- `requirements.txt` - Python dependencies

## Requirements

- Windows
- Python 3.11 recommended
- Webcam
- Microphone (for voice control)

## Setup

From the workspace root:

```powershell
py -3.11 -m venv .venv311
Set-Location .\mm
..\.venv311\Scripts\python.exe -m pip install --upgrade pip
..\.venv311\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
Set-Location .\mm
..\.venv311\Scripts\python.exe .\main.py
```

## Keyboard Controls

- `Q` - quit
- `G` - toggle gesture control
- `V` - toggle voice control
- `S` - print gesture and voice cheat sheet

## Notes

- This project uses MediaPipe hand solutions API and is pinned to `mediapipe==0.10.14`.
- If you run with Python 3.13 and newer MediaPipe builds, gesture mode may be disabled due to API mismatch.
- Voice recognition uses Google speech recognition through `SpeechRecognition`.

## Troubleshooting

- Camera not opening:
  - Check if another app is using the webcam.
  - Try changing `CAMERA_INDEX` in `config.py`.

- Voice not working:
  - Confirm microphone permissions in Windows.
  - Reinstall `pyaudio` in the same virtual environment used to run the app.

- Commands feel too sensitive/slow:
  - Tune `MOUSE_SMOOTHING`, `CLICK_THRESHOLD`, and `SCROLL_SPEED` in `config.py`.
