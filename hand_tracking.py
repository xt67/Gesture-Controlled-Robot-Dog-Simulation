#dev/creator=tubakhxn
import os
import cv2
import numpy as np

HAND_CONNECTIONS = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11),
                    (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]
TASK_MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "hand_landmarker.task")


class HandTracker:
    def __init__(self):
        import mediapipe as mp
        self.backend = None
        self._ts = 0
        if hasattr(mp, "solutions") and hasattr(mp.solutions, "hands"):
            self._hands = mp.solutions.hands.Hands(static_image_mode=False, max_num_hands=1, model_complexity=1,
                                                   min_detection_confidence=0.6, min_tracking_confidence=0.5)
            self.backend = "legacy"
        else:
            from mediapipe.tasks import python as mpt
            from mediapipe.tasks.python import vision
            if not os.path.isfile(TASK_MODEL):
                raise RuntimeError("hand_landmarker.task missing - run setup_check.py (needs internet once)")
            opts = vision.HandLandmarkerOptions(
                base_options=mpt.BaseOptions(model_asset_path=TASK_MODEL),
                running_mode=vision.RunningMode.VIDEO, num_hands=1,
                min_hand_detection_confidence=0.6, min_tracking_confidence=0.5)
            self._hands = vision.HandLandmarker.create_from_options(opts)
            self._mp = mp
            self.backend = "tasks"

    def detect(self, rgb):
        if self.backend == "legacy":
            r = self._hands.process(rgb)
            if not r.multi_hand_landmarks:
                return None, 0.0
            lm = [(p.x, p.y) for p in r.multi_hand_landmarks[0].landmark]
            conf = r.multi_handedness[0].classification[0].score if r.multi_handedness else 0.0
            return lm, float(conf)
        self._ts += 33
        img = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        r = self._hands.detect_for_video(img, self._ts)
        if not r.hand_landmarks:
            return None, 0.0
        lm = [(p.x, p.y) for p in r.hand_landmarks[0]]
        conf = r.handedness[0][0].score if r.handedness else 0.0
        return lm, float(conf)

    def close(self):
        try:
            self._hands.close()
        except Exception:
            pass


def draw_hand(img, lm, color=(0, 255, 120)):
    h, w = img.shape[:2]
    pts = [(int(x * w), int(y * h)) for x, y in lm]
    for a, b in HAND_CONNECTIONS:
        cv2.line(img, pts[a], pts[b], (255, 200, 60), 2, cv2.LINE_AA)
    for p in pts:
        cv2.circle(img, p, 4, color, -1, cv2.LINE_AA)
