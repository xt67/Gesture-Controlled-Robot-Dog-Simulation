#dev/creator=tubakhxn
import math
import time
from dataclasses import dataclass, field

WRIST = 0
FINGERS = {"index": (5, 6, 8), "middle": (9, 10, 12), "ring": (13, 14, 16), "pinky": (17, 18, 20)}
PALM_PTS = (0, 5, 9, 13, 17)

FIST, ONE, TWO, THREE, FIVE, OTHER = "FIST", "ONE", "TWO", "THREE", "FIVE", "OTHER"
NAMES = {FIST: "STOP (FIST)", ONE: "BACKWARD (1 FINGER)", TWO: "SIT (2 FINGERS)",
         THREE: "JUMP (3 FINGERS)", FIVE: "FORWARD (5 FINGERS)"}
DEFAULT_CONFIRM = {FIST: 3, ONE: 6, TWO: 8, THREE: 9, FIVE: 6, OTHER: 4}


@dataclass
class GestureResult:
    name: str = "NO HAND"
    raw: str = "NONE"
    confirmed: str = "NONE"
    vx: float = 0.0
    vy: float = 0.0
    wz: float = 0.0
    jump: bool = False
    sit: bool = False
    fingers: int = -1
    center: tuple = (0.5, 0.5)
    tracking: bool = False
    confidence: float = 0.0
    calibrating: float = 0.0
    stamp: float = field(default_factory=time.time)


def _d(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def finger_states(lm):
    w = lm[WRIST]
    states = {}
    for name, (mcp, pip, tip) in FINGERS.items():
        d_tip, d_pip, d_mcp = _d(lm[tip], w), _d(lm[pip], w), _d(lm[mcp], w)
        states[name] = (d_tip > d_pip * 1.06) and (d_tip > d_mcp * 1.35)
    return states


def classify_static(lm):
    n = sum(finger_states(lm).values())
    if n == 0:
        return FIST, 0
    if n == 1:
        return ONE, 1
    if n == 2:
        return TWO, 2
    if n == 3:
        return THREE, 3
    if n == 4:
        return FIVE, 5
    return OTHER, n


def palm_center(lm):
    xs = sum(lm[i][0] for i in PALM_PTS) / len(PALM_PTS)
    ys = sum(lm[i][1] for i in PALM_PTS) / len(PALM_PTS)
    return xs, ys


class GestureRecognizer:
    def __init__(self, cfg):
        g = cfg["gesture"]
        self.need = dict(DEFAULT_CONFIRM)
        self.need.update(g.get("confirm_frames", {}))
        self.lost_timeout = g["lost_timeout_s"]
        self.speed = float(g.get("walk_speed", 1.0))
        self.reset()

    def reset(self):
        self.confirmed = "NONE"
        self._cand, self._cand_n = "NONE", 0
        self._ema = None
        self._jump_armed = True
        self._sit = False
        self._last_seen = 0.0
        self.last = GestureResult()

    def update(self, lm, confidence=0.0, now=None):
        now = time.time() if now is None else now
        if lm is None:
            if now - self._last_seen > self.lost_timeout:
                self.confirmed, self._cand, self._cand_n, self._ema = "NONE", "NONE", 0, None
                self._jump_armed = True
                self.last = GestureResult(name="NO HAND (SAFE HOLD)", tracking=False, stamp=now, sit=self._sit)
            return self.last
        self._last_seen = now
        raw, n = classify_static(lm)
        if raw == self._cand:
            self._cand_n += 1
        else:
            self._cand, self._cand_n = raw, 1
        if self._cand_n >= self.need.get(raw, 4) and raw != self.confirmed:
            self.confirmed = raw
            if raw != THREE:
                self._jump_armed = True
            if raw in (FIST, ONE, THREE, FIVE):
                self._sit = False
            elif raw == TWO:
                self._sit = True
        c = palm_center(lm)
        a = 0.45
        self._ema = c if self._ema is None else (self._ema[0] + a * (c[0] - self._ema[0]),
                                                  self._ema[1] + a * (c[1] - self._ema[1]))
        res = GestureResult(raw=raw, confirmed=self.confirmed, fingers=n, center=self._ema,
                            tracking=True, confidence=confidence, stamp=now, sit=self._sit)
        if self.confirmed == FIVE:
            res.vx = self.speed
        elif self.confirmed == ONE:
            res.vx = -self.speed
        elif self.confirmed == THREE and self._jump_armed and self._cand_n >= self.need[THREE] and raw == THREE:
            res.jump = True
            self._jump_armed = False
        if self.confirmed in NAMES:
            res.name = NAMES[self.confirmed]
        else:
            res.name = "HOLD (UNRECOGNISED)" if raw == OTHER else "DETECTING..."
        self.last = res
        return res
