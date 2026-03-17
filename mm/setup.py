# setup.py — Automated Setup & Installation Script
#
# Run this ONCE after cloning the project:
#   python setup.py
#
# It will:
#   1. Check Python version
#   2. Install all dependencies (with fallback for optional ones)
#   3. Download spaCy language model
#   4. Create required folders
#   5. Run a quick hardware check (camera + microphone)
#   6. Launch the controller

import subprocess
import sys
import os
import platform

REQUIRED = [
    "opencv-python",
    "mediapipe",
    "numpy",
    "pyautogui",
    "pynput",
    "SpeechRecognition",
    "pyaudio",
    "pyttsx3",
    "scikit-learn",
    "joblib",
    "PyQt5",
    "Pillow",
    "screeninfo",
    "psutil",
    "keyboard",
]

OPTIONAL = [
    ("pygetwindow",     "App-aware profile switching"),
    ("pvporcupine",     "Wake word detection"),
    ("openai-whisper",  "Offline voice recognition"),
    ("vosk",            "Alternative offline voice"),
    ("spacy",           "NLP intent matching"),
    ("deepface",        "Emotion/fatigue detection"),
    ("pygame",          "Screen drawing overlay"),
    ("pystray",         "System tray icon"),
    ("tensorflow",      "Neural network gesture classifier"),
]


def run(cmd, check=True):
    return subprocess.run(cmd, shell=True, check=check,
                          capture_output=True, text=True)


def pip_install(package: str) -> bool:
    result = run(f"{sys.executable} -m pip install {package}", check=False)
    return result.returncode == 0


def check_python():
    print("\n[Setup] Checking Python version...")
    v = sys.version_info
    if v.major < 3 or (v.major == 3 and v.minor < 9):
        print(f"  ✗ Python {v.major}.{v.minor} detected — need 3.9+")
        sys.exit(1)
    print(f"  ✓ Python {v.major}.{v.minor}.{v.micro}")


def install_required():
    print("\n[Setup] Installing required packages...")
    failed = []
    for pkg in REQUIRED:
        print(f"  Installing {pkg}...", end=" ", flush=True)
        if pip_install(pkg):
            print("✓")
        else:
            print("✗ FAILED")
            failed.append(pkg)

    # Windows: pyaudio needs special handling
    if platform.system() == "Windows" and "pyaudio" in failed:
        print("\n  [!] pyaudio failed. Trying pipwin...")
        pip_install("pipwin")
        if pip_install("pipwin && pipwin install pyaudio"):
            failed.remove("pyaudio")

    if failed:
        print(f"\n  [!] Failed to install: {failed}")
        print("      These are required. Fix errors and re-run setup.py")
    else:
        print("\n  All required packages installed.")


def install_optional():
    print("\n[Setup] Installing optional packages...")
    print("  (These add features but are not required to run)")
    skipped = []
    for pkg, description in OPTIONAL:
        print(f"  [{description}] Installing {pkg}...", end=" ", flush=True)
        if pip_install(pkg):
            print("✓")
        else:
            print("✗ (skipped)")
            skipped.append(pkg)

    if skipped:
        print(f"\n  Skipped optional: {skipped}")
        print("  You can install them manually later with: pip install <name>")


def download_spacy_model():
    print("\n[Setup] Downloading spaCy language model (en_core_web_sm)...")
    try:
        result = run(f"{sys.executable} -m spacy download en_core_web_sm",
                     check=False)
        if result.returncode == 0:
            print("  ✓ spaCy model downloaded")
        else:
            print("  ✗ Could not download spaCy model (NLP will use fallback)")
    except Exception as e:
        print(f"  ✗ {e}")


def create_directories():
    print("\n[Setup] Creating project directories...")
    dirs = ["profiles", "gestures", "macros", "models", "assets", "logs"]
    for d in dirs:
        os.makedirs(d, exist_ok=True)
        print(f"  ✓ {d}/")


def check_hardware():
    print("\n[Setup] Checking hardware...")

    # Camera check
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            if ret:
                h, w = frame.shape[:2]
                print(f"  ✓ Camera: {w}x{h}")
            else:
                print("  ✗ Camera opened but cannot read frames")
        else:
            print("  ✗ No camera found at index 0")
    except Exception as e:
        print(f"  ✗ Camera check failed: {e}")

    # Microphone check
    try:
        import speech_recognition as sr
        r   = sr.Recognizer()
        mic = sr.Microphone()
        with mic as src:
            r.adjust_for_ambient_noise(src, duration=0.5)
        print(f"  ✓ Microphone: energy threshold = {int(r.energy_threshold)}")
    except Exception as e:
        print(f"  ✗ Microphone check failed: {e}")

    # Screen size
    try:
        import pyautogui
        w, h = pyautogui.size()
        print(f"  ✓ Screen: {w}x{h}")
    except Exception as e:
        print(f"  ✗ Screen size check failed: {e}")


def write_config_defaults():
    """Update config.py with detected screen dimensions."""
    try:
        import pyautogui
        sw, sh = pyautogui.size()
        config_path = "config.py"
        if os.path.exists(config_path):
            with open(config_path) as f:
                content = f.read()
            content = content.replace(
                "SCREEN_WIDTH  = 1920", f"SCREEN_WIDTH  = {sw}")
            content = content.replace(
                "SCREEN_HEIGHT = 1080", f"SCREEN_HEIGHT = {sh}")
            with open(config_path, "w") as f:
                f.write(content)
            print(f"\n[Setup] config.py updated: {sw}x{sh} screen")
    except Exception:
        pass


def print_summary():
    print("\n" + "="*55)
    print("  Setup Complete!")
    print("="*55)
    print("  Run the controller:")
    print("    python main.py           # Headless mode")
    print("    python main.py --gui     # With dashboard")
    print("    python main.py --train   # Train custom gestures")
    print("")
    print("  Gesture cheat sheet:")
    print("    ☝ Index finger  → Move cursor")
    print("    🤏 Pinch        → Left click")
    print("    ✊ Fist         → Right click")
    print("    ✌ 2 fingers    → Scroll up")
    print("    🤟 3 fingers    → Scroll down")
    print("")
    print("  Voice examples:")
    print("    'next slide'   'bold'   'save'   'undo'")
    print("    'start dictation'   'volume up'")
    print("    'start drawing'     'presentation mode'")
    print("="*55 + "\n")


if __name__ == "__main__":
    print("="*55)
    print("  Hand & Voice Controller — Setup")
    print("="*55)

    check_python()
    install_required()
    install_optional()
    download_spacy_model()
    create_directories()
    check_hardware()
    write_config_defaults()
    print_summary()
