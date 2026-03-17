# dashboard_gui.py — Feature #12 + #13: GUI Dashboard + System Tray
#
# Full control panel with:
#   - Live camera feed showing hand landmarks
#   - Real-time gesture + voice log
#   - Profile switcher
#   - Toggle switches for each module
#   - System tray icon (minimizes to tray)
#   - Gesture cheat sheet
#
# Run standalone: python dashboard_gui.py
# Or import and call DashboardGUI().run()

import sys
import time
import threading
import queue
import cv2
import numpy as np

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QTextEdit, QGroupBox,
    QCheckBox, QSlider, QTabWidget, QFrame, QScrollArea,
    QSystemTrayIcon, QMenu, QAction, QSizePolicy
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject, QThread
from PyQt5.QtGui import QImage, QPixmap, QIcon, QColor, QPalette, QFont

try:
    import pystray
    from PIL import Image as PilImage
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False


# ── Signal bridge (thread-safe camera → GUI) ─────────────────────────────────
class Signals(QObject):
    frame_ready   = pyqtSignal(np.ndarray)
    log_message   = pyqtSignal(str, str)  # (message, level)
    gesture_detected = pyqtSignal(str)
    voice_detected   = pyqtSignal(str)
    profile_changed  = pyqtSignal(str)
    status_update    = pyqtSignal(str)


signals = Signals()


# ── Log record ────────────────────────────────────────────────────────────────
def log(msg: str, level: str = "info"):
    """Call from anywhere to add a message to the dashboard log."""
    signals.log_message.emit(msg, level)


# ── Main Dashboard Window ─────────────────────────────────────────────────────
class DashboardGUI(QMainWindow):
    def __init__(self, controller=None):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Hand & Voice Controller — Dashboard")
        self.setMinimumSize(1100, 720)
        self._setup_style()
        self._build_ui()
        self._connect_signals()
        self._setup_tray()
        self._start_clock()

    # ── Styling ───────────────────────────────────────────────────────────────

    def _setup_style(self):
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #1a1a2e; color: #e0e0e0; }
            QGroupBox {
                border: 1px solid #2d2d4e;
                border-radius: 8px;
                margin-top: 8px;
                padding: 8px;
                font-weight: bold;
                color: #a0a0c0;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; }
            QPushButton {
                background: #16213e;
                border: 1px solid #0f3460;
                border-radius: 6px;
                padding: 6px 14px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QPushButton:hover  { background: #0f3460; }
            QPushButton:pressed{ background: #533483; }
            QPushButton.active { background: #533483; border-color: #7c4dff; }
            QComboBox {
                background: #16213e; border: 1px solid #0f3460;
                border-radius: 6px; padding: 4px 8px; color: #e0e0e0;
            }
            QComboBox::drop-down { border: none; }
            QTextEdit {
                background: #0d0d1a; border: 1px solid #2d2d4e;
                border-radius: 6px; color: #b0ffb0; font-family: monospace;
                font-size: 12px;
            }
            QSlider::groove:horizontal {
                background: #2d2d4e; height: 6px; border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #7c4dff; width: 16px; height: 16px;
                margin: -5px 0; border-radius: 8px;
            }
            QSlider::sub-page:horizontal { background: #533483; border-radius: 3px; }
            QTabWidget::pane { border: 1px solid #2d2d4e; border-radius: 8px; }
            QTabBar::tab {
                background: #16213e; border: 1px solid #2d2d4e;
                padding: 6px 16px; margin-right: 2px; border-radius: 4px 4px 0 0;
            }
            QTabBar::tab:selected { background: #533483; color: white; }
            QCheckBox { spacing: 8px; }
            QCheckBox::indicator {
                width: 18px; height: 18px; border-radius: 4px;
                border: 2px solid #533483;
            }
            QCheckBox::indicator:checked { background: #7c4dff; }
            QLabel#title { font-size: 18px; font-weight: bold; color: #c080ff; }
            QLabel#status { font-size: 12px; color: #80c0ff; }
        """)

    # ── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setSpacing(10)
        root.setContentsMargins(10, 10, 10, 10)

        # ── Left column: camera feed + status ─────────────────────────
        left = QVBoxLayout()
        left.setSpacing(8)

        title = QLabel("🖐  Hand & Voice Controller")
        title.setObjectName("title")
        left.addWidget(title)

        self.camera_label = QLabel()
        self.camera_label.setFixedSize(480, 360)
        self.camera_label.setStyleSheet(
            "background: #0d0d1a; border: 1px solid #533483; border-radius: 8px;")
        self.camera_label.setAlignment(Qt.AlignCenter)
        self.camera_label.setText("Camera starting...")
        left.addWidget(self.camera_label)

        # Status bar
        self.status_label = QLabel("● Ready")
        self.status_label.setObjectName("status")
        left.addWidget(self.status_label)

        # Gesture + voice current
        info_row = QHBoxLayout()
        self.gesture_badge = self._badge("Gesture", "#533483")
        self.voice_badge   = self._badge("Voice",   "#0f3460")
        self.profile_badge = self._badge("Profile", "#1a4d1a")
        info_row.addWidget(self.gesture_badge)
        info_row.addWidget(self.voice_badge)
        info_row.addWidget(self.profile_badge)
        left.addLayout(info_row)

        left.addStretch()
        root.addLayout(left, stretch=2)

        # ── Right column: tabs ─────────────────────────────────────────
        right = QVBoxLayout()
        tabs  = QTabWidget()

        tabs.addTab(self._build_controls_tab(),   "Controls")
        tabs.addTab(self._build_profiles_tab(),   "Profiles")
        tabs.addTab(self._build_gestures_tab(),   "Gesture Map")
        tabs.addTab(self._build_log_tab(),        "Live Log")
        tabs.addTab(self._build_settings_tab(),   "Settings")

        right.addWidget(tabs)
        root.addLayout(right, stretch=3)

    def _badge(self, label: str, color: str) -> QLabel:
        b = QLabel(f"  {label}: —  ")
        b.setStyleSheet(f"""
            background: {color}; border-radius: 5px; padding: 4px 8px;
            color: white; font-size: 12px; font-weight: bold;
        """)
        return b

    # ── Controls tab ──────────────────────────────────────────────────────────

    def _build_controls_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(10)

        # Module toggles
        grp = QGroupBox("Modules")
        g   = QVBoxLayout(grp)
        self.cb_gesture  = QCheckBox("Hand Gesture Control");  self.cb_gesture.setChecked(True)
        self.cb_voice    = QCheckBox("Voice Commands");         self.cb_voice.setChecked(True)
        self.cb_wake     = QCheckBox("Wake Word Detection");    self.cb_wake.setChecked(False)
        self.cb_fatigue  = QCheckBox("Fatigue Detection");      self.cb_fatigue.setChecked(False)
        self.cb_dynamic  = QCheckBox("Dynamic Gestures");       self.cb_dynamic.setChecked(True)
        self.cb_drawing  = QCheckBox("Drawing Overlay");        self.cb_drawing.setChecked(False)
        self.cb_vkb      = QCheckBox("Virtual Keyboard");       self.cb_vkb.setChecked(False)
        self.cb_tts      = QCheckBox("Audio Feedback (TTS)");   self.cb_tts.setChecked(True)
        for cb in [self.cb_gesture, self.cb_voice, self.cb_wake, self.cb_fatigue,
                   self.cb_dynamic, self.cb_drawing, self.cb_vkb, self.cb_tts]:
            g.addWidget(cb)
        lay.addWidget(grp)

        # Quick actions
        grp2 = QGroupBox("Quick Actions")
        g2   = QHBoxLayout(grp2)
        for label, fn in [
            ("▶ Start",       self._start_all),
            ("⏹ Stop",        self._stop_all),
            ("🖥 Screenshot",  self._screenshot),
            ("🗑 Clear Log",   self._clear_log),
        ]:
            btn = QPushButton(label)
            btn.clicked.connect(fn)
            g2.addWidget(btn)
        lay.addWidget(grp2)
        lay.addStretch()
        return w

    # ── Profiles tab ──────────────────────────────────────────────────────────

    def _build_profiles_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)

        grp = QGroupBox("Active Profile")
        g   = QVBoxLayout(grp)
        self.profile_combo = QComboBox()
        self.profile_combo.addItems(
            ["default", "presentation", "writing", "browser", "gaming"])
        self.profile_combo.currentTextChanged.connect(self._on_profile_change)
        g.addWidget(self.profile_combo)

        self.cb_auto_profile = QCheckBox("Auto-detect profile from active window")
        self.cb_auto_profile.setChecked(True)
        g.addWidget(self.cb_auto_profile)
        lay.addWidget(grp)

        grp2 = QGroupBox("Profile Info")
        g2   = QVBoxLayout(grp2)
        self.profile_info = QLabel("Select a profile to see its details.")
        self.profile_info.setWordWrap(True)
        g2.addWidget(self.profile_info)
        lay.addWidget(grp2)

        lay.addStretch()
        return w

    # ── Gesture map tab ───────────────────────────────────────────────────────

    def _build_gestures_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner  = QWidget()
        grid   = QVBoxLayout(inner)

        gestures = {
            "☝  Index up":          "Move mouse cursor",
            "🤏 Pinch":              "Left click",
            "👌 OK sign":            "Double click",
            "✊ Fist":               "Right click",
            "✌  Two fingers close":  "Scroll up",
            "🤟 Three fingers":       "Scroll down / prev slide",
            "🖐  Open palm":          "Screenshot",
            "👍 Thumb up":           "Volume up",
            "👎 Thumb down":         "Volume down",
            "✌  Peace (spread)":     "Next slide (PPT)",
            "🤙 Pinky up":           "Minimize window",
            "〰 Swipe left":         "Browser back",
            "〰 Swipe right":        "Browser forward",
            "↑  Swipe up":           "Maximize window",
            "↓  Swipe down":         "Minimize window",
            "🔄 Circle CW":          "Open Start Menu",
            "🔄 Circle CCW":         "Close window",
            "〰 Hand shake":         "Undo",
        }
        for gesture, action in gestures.items():
            row = QHBoxLayout()
            g   = QLabel(gesture);  g.setFixedWidth(200)
            a   = QLabel(action);   a.setStyleSheet("color: #80c0ff;")
            row.addWidget(g); row.addWidget(a)
            grid.addLayout(row)
            sep = QFrame(); sep.setFrameShape(QFrame.HLine)
            sep.setStyleSheet("color: #2d2d4e;")
            grid.addWidget(sep)

        scroll.setWidget(inner)
        lay.addWidget(scroll)
        return w

    # ── Log tab ───────────────────────────────────────────────────────────────

    def _build_log_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        lay.addWidget(self.log_view)
        return w

    # ── Settings tab ─────────────────────────────────────────────────────────

    def _build_settings_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)

        grp = QGroupBox("Mouse Sensitivity")
        g   = QHBoxLayout(grp)
        g.addWidget(QLabel("Slow"))
        self.slider_sensitivity = QSlider(Qt.Horizontal)
        self.slider_sensitivity.setRange(1, 30)
        self.slider_sensitivity.setValue(15)
        g.addWidget(self.slider_sensitivity)
        g.addWidget(QLabel("Fast"))
        lay.addWidget(grp)

        grp2 = QGroupBox("Mouse Smoothing")
        g2   = QHBoxLayout(grp2)
        g2.addWidget(QLabel("Jittery"))
        self.slider_smoothing = QSlider(Qt.Horizontal)
        self.slider_smoothing.setRange(1, 20)
        self.slider_smoothing.setValue(7)
        g2.addWidget(self.slider_smoothing)
        g2.addWidget(QLabel("Smooth"))
        lay.addWidget(grp2)

        grp3 = QGroupBox("Voice")
        g3   = QVBoxLayout(grp3)
        self.cb_whisper = QCheckBox("Use Whisper (offline recognition)")
        g3.addWidget(self.cb_whisper)
        lay.addWidget(grp3)

        lay.addStretch()
        return w

    # ── Signal connections ────────────────────────────────────────────────────

    def _connect_signals(self):
        signals.frame_ready.connect(self._update_camera)
        signals.log_message.connect(self._append_log)
        signals.gesture_detected.connect(
            lambda g: self.gesture_badge.setText(f"  Gesture: {g}  "))
        signals.voice_detected.connect(
            lambda v: self.voice_badge.setText(f"  Voice: {v[:20]}  "))
        signals.profile_changed.connect(
            lambda p: self.profile_badge.setText(f"  Profile: {p}  "))
        signals.status_update.connect(
            lambda s: self.status_label.setText(f"● {s}"))

    # ── Camera frame update ───────────────────────────────────────────────────

    def _update_camera(self, frame: np.ndarray):
        rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        img  = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        pix  = QPixmap.fromImage(img).scaled(
            480, 360, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.camera_label.setPixmap(pix)

    # ── Log ───────────────────────────────────────────────────────────────────

    def _append_log(self, msg: str, level: str):
        colors = {"info": "#b0ffb0", "warn": "#ffdd80", "error": "#ff8080",
                  "gesture": "#c080ff", "voice": "#80c0ff"}
        color  = colors.get(level, "#b0ffb0")
        ts     = time.strftime("%H:%M:%S")
        self.log_view.append(
            f'<span style="color:#666">[{ts}]</span> '
            f'<span style="color:{color}">{msg}</span>'
        )
        sb = self.log_view.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _clear_log(self):
        self.log_view.clear()

    # ── Actions ───────────────────────────────────────────────────────────────

    def _start_all(self):
        signals.status_update.emit("All modules running")
        log("▶ All modules started", "info")

    def _stop_all(self):
        signals.status_update.emit("Stopped")
        log("⏹ All modules stopped", "warn")

    def _screenshot(self):
        import pyautogui
        ts = time.strftime("%Y%m%d_%H%M%S")
        pyautogui.screenshot(f"screenshot_{ts}.png")
        log(f"📸 Screenshot saved: screenshot_{ts}.png", "info")

    def _on_profile_change(self, name: str):
        descriptions = {
            "default":      "General use — mouse, click, scroll",
            "presentation": "PowerPoint / presentation mode — optimised gestures",
            "writing":      "Word / text editing — formatting shortcuts",
            "browser":      "Web browser — tab management, navigation",
            "gaming":       "Gaming / media — fast response, media controls",
        }
        self.profile_info.setText(descriptions.get(name, ""))
        signals.profile_changed.emit(name)
        log(f"👤 Switched to profile: {name}", "info")

    # ── Clock ─────────────────────────────────────────────────────────────────

    def _start_clock(self):
        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)

    def _tick(self):
        self.setWindowTitle(
            f"Hand & Voice Controller — {time.strftime('%H:%M:%S')}")

    # ── System Tray ───────────────────────────────────────────────────────────

    def _setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self)
        # Create a simple icon programmatically
        pix = QPixmap(32, 32)
        pix.fill(QColor("#7c4dff"))
        self.tray.setIcon(QIcon(pix))
        self.tray.setToolTip("Hand & Voice Controller")

        menu = QMenu()
        menu.addAction("Show Dashboard",   self.show)
        menu.addAction("Start All",        self._start_all)
        menu.addAction("Stop All",         self._stop_all)
        menu.addSeparator()
        menu.addAction("Quit",             QApplication.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show()
            self.raise_()

    def closeEvent(self, event):
        """Minimise to tray instead of closing."""
        if hasattr(self, "tray"):
            event.ignore()
            self.hide()
            self.tray.showMessage(
                "Still running",
                "Hand & Voice Controller is in the system tray.",
                QSystemTrayIcon.Information, 2000
            )
        else:
            event.accept()

    # ── Run ───────────────────────────────────────────────────────────────────

    @staticmethod
    def run(controller=None):
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        win = DashboardGUI(controller)
        win.show()
        sys.exit(app.exec_())


if __name__ == "__main__":
    DashboardGUI.run()
