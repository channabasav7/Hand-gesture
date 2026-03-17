# custom_gesture_trainer.py — Feature #2 + #15: Custom Gesture Recorder & ML Classifier
#
# TRAINING MODE:  python custom_gesture_trainer.py --train
#   - Press a key (0-9, a-z) to label a gesture
#   - Hold your gesture and press SPACE to capture 30 samples
#   - Repeat for each gesture you want to teach
#   - Press S to save and train the model
#
# LIVE TEST:      python custom_gesture_trainer.py --test
#   - Runs the trained model live on camera
#
# The trained model is saved to models/custom_gesture_model.pkl

import cv2
import mediapipe as mp
import numpy as np
import os
import json
import pickle
import argparse
from collections import defaultdict

try:
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.preprocessing import LabelEncoder
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import classification_report
    import joblib
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("[Trainer] scikit-learn not installed. Training unavailable.")

MODELS_DIR   = "models"
DATA_FILE    = "gestures/gesture_data.json"
MODEL_FILE   = "models/custom_gesture_model.pkl"
ENCODER_FILE = "models/label_encoder.pkl"
SAMPLES_PER_GESTURE = 60   # Frames to capture per gesture


# ── Feature extraction ────────────────────────────────────────────────────────

def landmarks_to_features(hand_landmarks):
    """
    Convert 21 MediaPipe landmarks (x, y, z each) into a normalised
    84-feature vector suitable for ML classifiers.

    Normalisation: translate so wrist = origin, scale by hand size.
    This makes the features position-invariant and size-invariant.
    """
    lm = hand_landmarks.landmark
    wrist = np.array([lm[0].x, lm[0].y, lm[0].z])

    coords = []
    for l in lm:
        coords.append([l.x - wrist[0], l.y - wrist[1], l.z - wrist[2]])

    coords = np.array(coords)

    # Scale by distance from wrist to middle finger MCP (landmark 9)
    scale = np.linalg.norm(coords[9]) + 1e-6
    coords /= scale

    # Also add pairwise finger tip distances (6 values) as extra features
    tips = [4, 8, 12, 16, 20]
    extra = []
    for i in range(len(tips)):
        for j in range(i+1, len(tips)):
            d = np.linalg.norm(coords[tips[i]] - coords[tips[j]])
            extra.append(d)

    return np.concatenate([coords.flatten(), extra])


# ── Trainer class ─────────────────────────────────────────────────────────────

class GestureTrainer:
    def __init__(self):
        os.makedirs(MODELS_DIR, exist_ok=True)
        os.makedirs("gestures", exist_ok=True)

        self.mp_hands   = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands      = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
        )
        self.cap = cv2.VideoCapture(0)
        self.data = defaultdict(list)   # label → list of feature vectors
        self._load_existing_data()

    def _load_existing_data(self):
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE) as f:
                raw = json.load(f)
            for label, samples in raw.items():
                self.data[label] = [np.array(s) for s in samples]
            total = sum(len(v) for v in self.data.values())
            print(f"[Trainer] Loaded existing data: {len(self.data)} gestures, {total} samples.")

    def _save_data(self):
        serializable = {k: [s.tolist() for s in v] for k, v in self.data.items()}
        with open(DATA_FILE, "w") as f:
            json.dump(serializable, f)
        print(f"[Trainer] Data saved to {DATA_FILE}")

    # ── Data collection ───────────────────────────────────────────────────────

    def collect_data(self):
        """Interactive training mode."""
        print("\n" + "="*55)
        print("  GESTURE TRAINER — Data Collection")
        print("="*55)
        print("  Type a label name (e.g. 'wave', 'thumbs_up') and press ENTER")
        print("  Then HOLD your gesture and press SPACE to capture samples.")
        print("  Press S to save and train.  Press Q to quit.")
        print("="*55 + "\n")

        current_label    = None
        capturing        = False
        capture_count    = 0
        status_msg       = "Type a label in the terminal, then press SPACE to capture"

        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)
            rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb)

            if results.multi_hand_landmarks:
                for hand_lms in results.multi_hand_landmarks:
                    self.mp_drawing.draw_landmarks(
                        frame, hand_lms, self.mp_hands.HAND_CONNECTIONS)

                    if capturing and capture_count < SAMPLES_PER_GESTURE:
                        features = landmarks_to_features(hand_lms)
                        self.data[current_label].append(features)
                        capture_count += 1
                        status_msg = (f"Capturing '{current_label}': "
                                      f"{capture_count}/{SAMPLES_PER_GESTURE}")
                        if capture_count >= SAMPLES_PER_GESTURE:
                            capturing  = False
                            status_msg = (f"Done! '{current_label}' has "
                                          f"{len(self.data[current_label])} samples. "
                                          f"Press SPACE for more or type a new label.")
                            print(f"[Trainer] Captured {SAMPLES_PER_GESTURE} samples for '{current_label}'")

            # Overlay
            cv2.putText(frame, status_msg, (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 100), 2)
            cv2.putText(frame, f"Label: {current_label or 'None'}",
                        (10, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)

            summary = " | ".join(f"{k}:{len(v)}" for k, v in self.data.items())
            cv2.putText(frame, summary[:70], (10, frame.shape[0]-15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1)

            cv2.imshow("Gesture Trainer — Q:quit  SPACE:capture  S:save+train", frame)
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                break
            elif key == ord(' '):
                if current_label:
                    capturing     = True
                    capture_count = 0
                else:
                    # Prompt for label in terminal
                    print("No label set. Enter label name:")
                    current_label = input("> ").strip().lower().replace(" ", "_")
            elif key == ord('s'):
                self._save_data()
                self.train_model()
            elif key == ord('n'):
                print("Enter new label name:")
                current_label = input("> ").strip().lower().replace(" ", "_")
                print(f"[Trainer] Label set to '{current_label}'. Press SPACE to capture.")

        self.cap.release()
        cv2.destroyAllWindows()

    # ── Model training ────────────────────────────────────────────────────────

    def train_model(self):
        if not SKLEARN_AVAILABLE:
            print("[Trainer] scikit-learn required for training.")
            return False

        X, y = [], []
        for label, samples in self.data.items():
            for s in samples:
                X.append(s)
                y.append(label)

        if len(set(y)) < 2:
            print("[Trainer] Need at least 2 gesture classes to train.")
            return False

        X = np.array(X)
        le = LabelEncoder()
        y_enc = le.fit_transform(y)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y_enc, test_size=0.2, random_state=42, stratify=y_enc
        )

        print(f"[Trainer] Training on {len(X_train)} samples, "
              f"testing on {len(X_test)} samples...")

        model = RandomForestClassifier(
            n_estimators=200, max_depth=15, random_state=42, n_jobs=-1
        )
        model.fit(X_train, y_train)

        acc = model.score(X_test, y_test) * 100
        print(f"[Trainer] Accuracy: {acc:.1f}%")
        print(classification_report(y_test, model.predict(X_test),
                                    target_names=le.classes_))

        joblib.dump(model, MODEL_FILE)
        joblib.dump(le,    ENCODER_FILE)
        print(f"[Trainer] Model saved to {MODEL_FILE}")
        return True

    # ── Live test ─────────────────────────────────────────────────────────────

    def live_test(self):
        if not os.path.exists(MODEL_FILE):
            print("[Trainer] No model found. Run with --train first.")
            return

        model = joblib.load(MODEL_FILE)
        le    = joblib.load(ENCODER_FILE)
        cap   = cv2.VideoCapture(0)
        hands = self.mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)

        print("[Trainer] Live test mode. Press Q to quit.")

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame   = cv2.flip(frame, 1)
            rgb     = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            label    = "No hand"
            conf_str = ""

            if results.multi_hand_landmarks:
                for hand_lms in results.multi_hand_landmarks:
                    self.mp_drawing.draw_landmarks(
                        frame, hand_lms, self.mp_hands.HAND_CONNECTIONS)
                    features = landmarks_to_features(hand_lms).reshape(1, -1)
                    pred     = model.predict(features)[0]
                    proba    = model.predict_proba(features)[0]
                    label    = le.inverse_transform([pred])[0]
                    conf     = proba[pred] * 100
                    conf_str = f"({conf:.0f}%)"

            color = (0, 255, 100) if label != "No hand" else (100, 100, 100)
            cv2.putText(frame, f"{label} {conf_str}", (10, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
            cv2.imshow("Custom Gesture Test — Q to quit", frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()


# ── CLI ───────────────────────────────────────────────────────────────────────

class CustomGestureClassifier:
    """Lightweight wrapper used by the main controller."""
    def __init__(self):
        self._model   = None
        self._encoder = None
        self._load()

    def _load(self):
        if os.path.exists(MODEL_FILE) and os.path.exists(ENCODER_FILE):
            self._model   = joblib.load(MODEL_FILE)
            self._encoder = joblib.load(ENCODER_FILE)
            print(f"[CustomGesture] Model loaded. Classes: {list(self._encoder.classes_)}")

    def predict(self, hand_landmarks) -> tuple:
        """Returns (label, confidence) or (None, 0) if no model."""
        if self._model is None:
            return None, 0
        features = landmarks_to_features(hand_landmarks).reshape(1, -1)
        pred     = self._model.predict(features)[0]
        proba    = self._model.predict_proba(features)[0]
        label    = self._encoder.inverse_transform([pred])[0]
        conf     = proba[pred]
        return label, conf

    def is_available(self):
        return self._model is not None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", action="store_true", help="Collect data and train")
    parser.add_argument("--test",  action="store_true", help="Live test trained model")
    args = parser.parse_args()

    trainer = GestureTrainer()
    if args.train:
        trainer.collect_data()
    elif args.test:
        trainer.live_test()
    else:
        print("Use --train or --test")
