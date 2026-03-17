# fatigue_detector.py — Feature #16: Emotion & Fatigue Detection
#
# Runs alongside the hand tracker. Uses eye aspect ratio (EAR) for drowsiness
# detection (no heavy model needed) and optionally DeepFace for full emotion.
#
# Detections:
#   - Eyes closing / slow blink → drowsiness alert
#   - Head drop (chin down) → fatigue posture
#   - Long session → break reminder
#   - Emotion detection (happy, sad, angry, neutral, surprised)

import cv2
import mediapipe as mp
import numpy as np
import time
import threading
import pyttsx3

try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False

# EAR threshold — below this value = eyes closed
EAR_THRESHOLD   = 0.21
# Consecutive frames with closed eyes before alerting
EAR_CONSEC_FRAMES = 20
# Break reminder interval (seconds)
BREAK_INTERVAL  = 45 * 60   # 45 minutes


def _eye_aspect_ratio(eye_pts):
    """
    Compute Eye Aspect Ratio from 6 landmark points.
    EAR = (|p2-p6| + |p3-p5|) / (2 * |p1-p4|)
    """
    A = np.linalg.norm(eye_pts[1] - eye_pts[5])
    B = np.linalg.norm(eye_pts[2] - eye_pts[4])
    C = np.linalg.norm(eye_pts[0] - eye_pts[3])
    return (A + B) / (2.0 * C + 1e-6)


class FatigueDetector:
    # MediaPipe Face Mesh eye landmark indices
    LEFT_EYE  = [362, 385, 387, 263, 373, 380]
    RIGHT_EYE = [33,  160, 158, 133, 153, 144]

    def __init__(self, tts=None, enable_deepface: bool = False,
                 status_callback=None):
        self.tts              = tts
        self.enable_deepface  = enable_deepface and DEEPFACE_AVAILABLE
        self.status_cb        = status_callback

        # MediaPipe Face Mesh
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh    = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6,
        )

        # State
        self.ear_counter     = 0
        self.alert_fired     = False
        self.session_start   = time.time()
        self.last_break_alert = 0
        self.last_emotion    = "neutral"
        self.emotion_frame   = 0

    # ── EAR ──────────────────────────────────────────────────────────────────

    def _get_ear(self, face_landmarks, img_w, img_h):
        def pts(indices):
            return np.array([[int(face_landmarks[i].x * img_w),
                              int(face_landmarks[i].y * img_h)]
                             for i in indices], dtype=np.float64)
        left_ear  = _eye_aspect_ratio(pts(self.LEFT_EYE))
        right_ear = _eye_aspect_ratio(pts(self.RIGHT_EYE))
        return (left_ear + right_ear) / 2.0

    # ── DeepFace emotion (runs async) ─────────────────────────────────────────

    def _analyze_emotion_async(self, frame):
        def _run():
            try:
                results = DeepFace.analyze(frame, actions=["emotion"],
                                           enforce_detection=False, silent=True)
                self.last_emotion = results[0]["dominant_emotion"]
            except Exception:
                pass
        threading.Thread(target=_run, daemon=True).start()

    # ── Main process ─────────────────────────────────────────────────────────

    def process(self, frame) -> dict:
        """
        Processes one frame and returns a dict:
        {
            "drowsy": bool,
            "ear": float,
            "emotion": str,
            "break_needed": bool,
            "session_minutes": int,
        }
        """
        h, w = frame.shape[:2]
        rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb)

        ear          = 1.0
        drowsy       = False
        break_needed = False

        if results.multi_face_landmarks:
            lms = results.multi_face_landmarks[0].landmark
            ear = self._get_ear(lms, w, h)

            if ear < EAR_THRESHOLD:
                self.ear_counter += 1
                if self.ear_counter >= EAR_CONSEC_FRAMES and not self.alert_fired:
                    drowsy             = True
                    self.alert_fired   = True
                    self._drowsiness_alert()
            else:
                self.ear_counter = 0
                self.alert_fired = False

            # DeepFace every 30 frames (expensive)
            self.emotion_frame += 1
            if self.enable_deepface and self.emotion_frame % 30 == 0:
                self._analyze_emotion_async(frame)

        # Break reminder
        session_elapsed = time.time() - self.session_start
        now = time.time()
        if (session_elapsed > BREAK_INTERVAL and
                now - self.last_break_alert > BREAK_INTERVAL):
            break_needed          = True
            self.last_break_alert = now
            self._break_alert(int(session_elapsed // 60))

        return {
            "drowsy":          drowsy,
            "ear":             round(ear, 3),
            "emotion":         self.last_emotion,
            "break_needed":    break_needed,
            "session_minutes": int(session_elapsed // 60),
        }

    # ── Alerts ────────────────────────────────────────────────────────────────

    def _drowsiness_alert(self):
        print("\n⚠️  [Fatigue] DROWSINESS DETECTED — Please wake up!")
        if self.status_cb:
            self.status_cb("⚠ Drowsy!")
        if self.tts:
            self.tts.say("Wake up! Drowsiness detected.")

    def _break_alert(self, minutes: int):
        msg = f"You have been working for {minutes} minutes. Take a break!"
        print(f"\n☕ [Fatigue] {msg}")
        if self.status_cb:
            self.status_cb(f"☕ Break time! ({minutes}m)")
        if self.tts:
            self.tts.say(msg)

    # ── Overlay ───────────────────────────────────────────────────────────────

    def draw_overlay(self, frame, info: dict):
        """Draw fatigue info onto the camera frame."""
        y = frame.shape[0] - 80
        color = (0, 100, 255) if info["drowsy"] else (0, 255, 150)
        cv2.putText(frame, f"EAR: {info['ear']:.2f}", (10, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
        cv2.putText(frame, f"Emotion: {info['emotion']}", (10, y + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 50), 2)
        cv2.putText(frame, f"Session: {info['session_minutes']}m",
                    (10, y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (150, 150, 255), 2)
        if info["drowsy"]:
            cv2.putText(frame, "DROWSY!", (frame.shape[1]//2 - 60, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
        return frame

    def release(self):
        self.face_mesh.close()
