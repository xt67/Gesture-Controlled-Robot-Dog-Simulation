#dev/creator=tubakhxn
import cv2
import numpy as np
from simulation import JOINTS

W, H = 1600, 960
BG, PANEL, EDGE = (26, 22, 20), (38, 33, 30), (70, 62, 56)
TXT, DIM = (235, 232, 228), (150, 145, 140)
GREEN, RED, AMBER, CYAN = (90, 220, 100), (70, 70, 235), (40, 190, 250), (230, 200, 70)
FONT = cv2.FONT_HERSHEY_SIMPLEX
SIM_RECT = (16, 72, 960, 660)
CAM_RECT = (992, 72, 592, 444)
TELE_RECT = (992, 528, 592, 204)


def put(img, text, x, y, s=0.55, c=TXT, t=1):
    cv2.putText(img, str(text), (x, y), FONT, s, c, t, cv2.LINE_AA)


def panel(img, x, y, w, h, title=None):
    cv2.rectangle(img, (x, y), (x + w, y + h), PANEL, -1)
    cv2.rectangle(img, (x, y), (x + w, y + h), EDGE, 1)
    if title:
        put(img, title, x + 10, y + 20, 0.48, CYAN)


def led(img, x, y, on, color=GREEN):
    cv2.circle(img, (x, y), 7, color if on else (60, 60, 60), -1, cv2.LINE_AA)
    cv2.circle(img, (x, y), 7, (200, 200, 200), 1, cv2.LINE_AA)


class Button:
    def __init__(self, bid, x, y, w, h):
        self.id, self.rect = bid, (x, y, w, h)

    def hit(self, px, py):
        x, y, w, h = self.rect
        return x <= px <= x + w and y <= py <= y + h


class Dashboard:
    NAME = "Go1 Gesture Control - MuJoCo"

    def __init__(self):
        by = 862
        self.buttons = [Button("cam", 16, by, 270, 50), Button("view", 302, by, 270, 50),
                        Button("pause", 588, by, 270, 50), Button("reset", 874, by, 270, 50),
                        Button("estop", 1160, by, 424, 50)]
        self.events = []
        self._drag = None
        self.view_name = "FRONT"
        cv2.namedWindow(self.NAME, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.NAME, 1500, int(1500 * H / W))
        cv2.setMouseCallback(self.NAME, self._mouse)

    @staticmethod
    def _in_sim(x, y):
        sx, sy, sw, sh = SIM_RECT
        return sx <= x <= sx + sw and sy <= y <= sy + sh

    def _mouse(self, ev, x, y, flags, param):
        if ev == cv2.EVENT_LBUTTONDOWN:
            for b in self.buttons:
                if b.hit(x, y):
                    self.events.append(b.id)
                    return
            if self._in_sim(x, y):
                self._drag = (x, y)
        elif ev == cv2.EVENT_MOUSEMOVE and self._drag is not None and (flags & cv2.EVENT_FLAG_LBUTTON):
            dx, dy = x - self._drag[0], y - self._drag[1]
            self._drag = (x, y)
            self.events.append(("orbit", dx, dy))
        elif ev == cv2.EVENT_LBUTTONUP:
            self._drag = None
        elif ev == cv2.EVENT_LBUTTONDBLCLK and self._in_sim(x, y):
            self.events.append("view")
        elif ev == cv2.EVENT_MOUSEWHEEL and self._in_sim(x, y):
            try:
                d = cv2.getMouseWheelDelta(flags)
            except Exception:
                d = 120 if flags > 0 else -120
            self.events.append(("zoom", 1 if d > 0 else -1))

    def pop_events(self):
        e, self.events = self.events, []
        return e

    def draw(self, s):
        img = np.full((H, W, 3), BG, np.uint8)
        cv2.rectangle(img, (0, 0), (W, 56), (45, 38, 34), -1)
        put(img, "UNITREE Go1  |  VISION GESTURE CONTROL", 18, 36, 0.85, TXT, 2)
        put(img, "MuJoCo physics  -  MediaPipe Hands  -  simulation only", 700, 36, 0.5, DIM)
        led(img, 1460, 28, s["tracking"], GREEN if s["tracking"] else RED)
        put(img, "HAND" if s["tracking"] else "NO HAND", 1474, 34, 0.5, GREEN if s["tracking"] else RED)
        led(img, 1548, 28, not s["estop"], GREEN if not s["estop"] else RED)
        put(img, "OK" if not s["estop"] else "E-STOP", 1560 - (0 if not s["estop"] else 8), 34, 0.45,
            GREEN if not s["estop"] else RED)
        x, y, w, h = SIM_RECT
        sim_img = s["sim_img"]
        if sim_img is not None:
            img[y:y + h, x:x + w] = cv2.cvtColor(cv2.resize(sim_img, (w, h)), cv2.COLOR_RGB2BGR)
        cv2.rectangle(img, (x, y), (x + w, y + h), EDGE, 1)
        put(img, f"MUJOCO LIVE  -  view: {self.view_name}  (drag = rotate, wheel = zoom, V = next view)", x + 12, y + 24, 0.5, CYAN)
        put(img, f"SIM {s['fps']:.0f} FPS", x + w - 120, y + 24, 0.5, GREEN)
        if s["paused"]:
            put(img, "PAUSED", x + w // 2 - 60, y + h // 2, 1.2, AMBER, 3)
        if s["estop"]:
            cv2.rectangle(img, (x, y), (x + w, y + h), RED, 4)
            put(img, "EMERGENCY STOP", x + w // 2 - 190, y + 70, 1.1, RED, 3)
        cx, cy, cw, ch = CAM_RECT
        panel(img, cx, cy, cw, ch)
        frame = s["cam_frame"]
        if frame is not None:
            fh, fw = frame.shape[:2]
            sc = min(cw / fw, ch / fh)
            nw, nh = int(fw * sc), int(fh * sc)
            ox, oy = cx + (cw - nw) // 2, cy + (ch - nh) // 2
            img[oy:oy + nh, ox:ox + nw] = cv2.resize(frame, (nw, nh))
        else:
            put(img, s["cam_status"], cx + 20, cy + ch // 2, 0.8, AMBER, 2)
            if s["cam_error"]:
                for i, ln in enumerate(self._wrap(s["cam_error"], 46)):
                    put(img, ln, cx + 20, cy + ch // 2 + 30 + 20 * i, 0.45, DIM)
        put(img, f"WEBCAM  {s['cam_fps']:.0f} FPS  [{s['backend']}]", cx + 10, cy + ch - 10, 0.5, GREEN if frame is not None else DIM)
        tx, ty, tw, th = TELE_RECT
        panel(img, tx, ty, tw, th, "TELEMETRY")
        rows = [
            ("Gesture", s["gesture"], GREEN if s["tracking"] else AMBER),
            ("Robot state", s["state"], RED if s["estop"] else GREEN),
            ("Direction", s["dir"], TXT),
            ("Hand tracking", f"{s['track_txt']}  conf {s['conf']:.2f}", GREEN if s["tracking"] else RED),
            ("Fingers up", s["fingers"], TXT),
            ("Jump", s["jump_txt"], GREEN if s["jump_ready"] else AMBER),
            ("Speed fwd/lat", f"{s['vx']:+.2f} / {s['vy']:+.2f} m/s", TXT),
            ("Body h / tilt", f"{s['z']:.3f} m / {s['tilt']:.1f} deg", TXT),
        ]
        for i, (k, v, c) in enumerate(rows):
            yy = ty + 44 + i * 19
            put(img, k, tx + 12, yy, 0.46, DIM)
            put(img, v, tx + 170, yy, 0.5, c)
        jx, jy, jw, jh = 16, 744, 1568, 100
        panel(img, jx, jy, jw, jh, "JOINT POSITIONS (deg)   hip / thigh / calf")
        q = np.degrees(s["joints"])
        for li, leg in enumerate(("FR", "FL", "RR", "RL")):
            bx = jx + 14 + li * 390
            put(img, leg, bx, jy + 48, 0.6, CYAN, 2)
            for ji, nm in enumerate(("hip", "thigh", "calf")):
                v = q[li * 3 + ji]
                put(img, f"{nm}", bx + 50 + ji * 95, jy + 44, 0.42, DIM)
                put(img, f"{v:+6.1f}", bx + 50 + ji * 95, jy + 66, 0.55, TXT)
                frac = float(np.clip((v + 180) / 360, 0, 1)) if False else float(np.clip(abs(v) / 150.0, 0, 1))
                cv2.rectangle(img, (bx + 50 + ji * 95, jy + 76), (bx + 120 + ji * 95, jy + 82), (60, 55, 50), -1)
                cv2.rectangle(img, (bx + 50 + ji * 95, jy + 76), (bx + 50 + ji * 95 + int(70 * frac), jy + 82), GREEN, -1)
        labels = {"cam": ("STOP WEBCAM" if s["cam_on"] else "START WEBCAM", (90, 70, 40)),
                  "view": ("VIEW: " + self.view_name + "  [V]", (90, 70, 40)),
                  "pause": ("RESUME  [P]" if s["paused"] else "PAUSE  [P]", (90, 70, 40)),
                  "reset": ("RESET ROBOT  [R]", (90, 70, 40)),
                  "estop": ("RELEASE E-STOP  [SPACE]" if s["estop"] else "EMERGENCY STOP  [SPACE]", (40, 40, 170))}
        for b in self.buttons:
            x, y, w, h = b.rect
            txt, col = labels[b.id]
            cv2.rectangle(img, (x, y), (x + w, y + h), col, -1)
            cv2.rectangle(img, (x, y), (x + w, y + h), (210, 210, 210) if b.id != "estop" else (120, 120, 255), 2)
            (tw_, th_), _ = cv2.getTextSize(txt, FONT, 0.62, 2)
            put(img, txt, x + (w - tw_) // 2, y + (h + th_) // 2, 0.62, TXT, 2)
        put(img, "GESTURES:  1 finger = BACK   |   2 fingers = SIT   |   3 fingers = JUMP   |   5 fingers = FORWARD   |   fist = STOP",
            20, 936, 0.58, AMBER, 1)
        cv2.imshow(self.NAME, img)

    @staticmethod
    def _wrap(t, n):
        words, lines, cur = t.split(), [], ""
        for w in words:
            if len(cur) + len(w) + 1 > n:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        return lines + ([cur] if cur else [])
