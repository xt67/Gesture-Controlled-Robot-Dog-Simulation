#dev/creator=tubakhxn
import os
import sys
import threading
import time
import cv2
import numpy as np
from hand_tracking import HandTracker, draw_hand


class CameraWorker(threading.Thread):
    def __init__(self, cfg, recognizer):
        super().__init__(daemon=True)
        self.cfg = cfg["camera"]
        self.rec = recognizer
        self.lock = threading.Lock()
        self.frame = None
        self.result = recognizer.last
        self.status = "OFF"
        self.fps = 0.0
        self.backend = "-"
        self._run = threading.Event()
        self._quit = False
        self.error = ""
        self._jump = False

    def enable(self, on=True):
        (self._run.set if on else self._run.clear)()

    @property
    def enabled(self):
        return self._run.is_set()

    def stop(self):
        self._quit = True
        self._run.set()

    def pop_jump(self):
        with self.lock:
            j, self._jump = self._jump, False
        return j

    def snapshot(self):
        with self.lock:
            return (None if self.frame is None else self.frame.copy()), self.result, self.status, self.fps

    def _open(self):
        idxs = [self.cfg["index"]] + [i for i in range(4) if i != self.cfg["index"]]
        for i in idxs:
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW) if sys.platform.startswith("win") else cv2.VideoCapture(i)
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cfg["width"])
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cfg["height"])
                ok, _ = cap.read()
                if ok:
                    return cap
            cap.release()
        return None

    def _set(self, status, err=""):
        with self.lock:
            self.status, self.error = status, err

    def run(self):
        tracker = None
        cap = None
        t_prev, fps_ema = time.time(), 0.0
        while not self._quit:
            if not self._run.is_set():
                if cap is not None:
                    cap.release()
                    cap = None
                self._set("OFF")
                self.rec.reset()
                with self.lock:
                    self.result = self.rec.last
                    self.frame = None
                self._run.wait(0.2)
                continue
            if tracker is None:
                try:
                    tracker = HandTracker()
                    self.backend = tracker.backend
                except Exception as e:
                    self._set("TRACKER ERROR", str(e))
                    self._run.clear()
                    continue
            if cap is None:
                self._set("OPENING CAMERA")
                cap = self._open()
                if cap is None:
                    self._set("NO CAMERA", "Could not open a webcam (check permissions / other apps using it).")
                    self._run.clear()
                    continue
            ok, frame = cap.read()
            if not ok:
                self._set("CAMERA READ FAIL")
                time.sleep(0.05)
                continue
            frame = cv2.flip(frame, 1)
            lm, conf = tracker.detect(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            res = self.rec.update(lm, conf)
            if lm is not None:
                draw_hand(frame, lm)
                cx, cy = int(res.center[0] * frame.shape[1]), int(res.center[1] * frame.shape[0])
                cv2.circle(frame, (cx, cy), 9, (0, 200, 255), 2, cv2.LINE_AA)
                fh, fw = frame.shape[:2]
                cv2.rectangle(frame, (0, 0), (fw, 34), (30, 26, 24), -1)
                cv2.putText(frame, f"{res.fingers if res.fingers >= 0 else '-'} fingers  ->  {res.name}", (10, 24),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (90, 220, 100) if res.tracking else (40, 190, 250), 2, cv2.LINE_AA)
            now = time.time()
            fps_ema = 0.9 * fps_ema + 0.1 / max(1e-3, now - t_prev)
            t_prev = now
            with self.lock:
                if res.jump:
                    self._jump = True
                self.frame, self.result, self.fps, self.status = frame, res, fps_ema, "TRACKING" if lm else "SEARCHING"
        if cap is not None:
            cap.release()
        if tracker is not None:
            tracker.close()
