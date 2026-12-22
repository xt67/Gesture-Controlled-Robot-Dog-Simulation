#dev/creator=tubakhxn
import argparse
import json
import math
import os
import sys
import threading
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)


def parse():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-cam", action="store_true", help="do not start the webcam automatically")
    ap.add_argument("--keyboard", action="store_true", help="keyboard fallback: W forward, S back, X sit/stand, J jump, F stop")
    ap.add_argument("--selftest", type=float, default=0.0, help="run N seconds headless-ish then exit (CI)")
    return ap.parse_args()


class PhysicsThread(threading.Thread):

    def __init__(self, sim, rc, dec, dt_ctrl):
        super().__init__(daemon=True)
        self.sim, self.rc, self.dec, self.dt_ctrl = sim, rc, dec, dt_ctrl
        self.paused, self.quit, self.rtf, self.i = False, False, 1.0, 0

    def run(self):
        last, acc = time.perf_counter(), 0.0
        while not self.quit:
            now = time.perf_counter()
            wall, last = now - last, now
            if self.paused:
                acc = 0.0
                time.sleep(0.01)
                continue
            acc = min(acc + wall, 0.1)
            n = 0
            with self.sim.lock:
                while acc >= self.sim.dt:
                    if self.i % self.dec == 0:
                        self.rc.update(self.dt_ctrl)
                    self.sim.step()
                    self.i += 1
                    acc -= self.sim.dt
                    n += 1
            if wall > 0:
                self.rtf = 0.95 * self.rtf + 0.05 * min(1.5, n * self.sim.dt / wall)
            time.sleep(0.002)


def main():
    args = parse()
    from simulation import Simulation
    from robot_controller import RobotController
    from gesture_recognition import GestureRecognizer
    from webcam import CameraWorker
    from dashboard import Dashboard
    import cv2
    import numpy as np

    cfg = json.load(open(os.path.join(ROOT, "config", "config.json")))
    sim = Simulation(cfg, ROOT)
    rc = RobotController(cfg, sim)
    rec = GestureRecognizer(cfg)
    cam = CameraWorker(cfg, rec)
    cam.start()
    if not args.no_cam:
        cam.enable(True)
    dash = Dashboard()

    dec = max(1, int(round(1.0 / (cfg["sim"]["control_hz"] * sim.dt))))
    dt_ctrl = dec * sim.dt
    phys = PhysicsThread(sim, rc, dec, dt_ctrl)
    phys.start()
    paused = False
    last = time.perf_counter()
    fps = 0.0
    key_cmd, key_until = (0, 0, 0), 0.0
    key_sit = False
    t_start = time.time()
    sim_img, last_render = None, 0.0
    sv = [0.0, 0.0]
    closed_n = 0

    def do_reset():
        with sim.lock:
            sim.reset()
            rc.reset()
        rec.reset()

    print("Gestures: 1 finger = back | 2 = sit | 3 = jump | 5 = forward | fist = stop")
    print("Keys: SPACE e-stop | P pause | R reset | V view | W webcam | mouse drag = rotate view, wheel = zoom | Q/ESC quit")
    while True:
        now = time.perf_counter()
        wall = min(now - last, 0.1)
        last = now
        fps = 0.9 * fps + 0.1 / max(wall, 1e-3)

        for ev in dash.pop_events():
            if isinstance(ev, tuple):
                if ev[0] == "orbit":
                    sim.orbit(ev[1], ev[2])
                elif ev[0] == "zoom":
                    sim.zoom(ev[1])
            elif ev == "view":
                dash.view_name = sim.next_view()
            elif ev == "cam":
                cam.enable(not cam.enabled)
            elif ev == "pause":
                paused = not paused
            elif ev == "reset":
                do_reset()
            elif ev == "estop":
                rc.set_estop(not rc.estop)
        k = cv2.waitKey(1) & 0xFF
        if k in (27, ord("q")):
            break
        if k == ord(" "):
            rc.set_estop(not rc.estop)
        elif k == ord("p"):
            paused = not paused
        elif k == ord("r"):
            do_reset()
        elif k == ord("v"):
            dash.view_name = sim.next_view()
        elif k == ord("w") and not args.keyboard:
            cam.enable(not cam.enabled)
        if args.keyboard and k != 255:
            m = {ord("w"): (1, 0, 0), ord("s"): (-1, 0, 0), ord("f"): (0, 0, 0)}
            if k in m:
                key_cmd, key_until = m[k], time.time() + 0.3
                key_sit = False
            elif k == ord("x"):
                key_sit = not key_sit
            elif k == ord("j"):
                rc.request_jump()

        frame, res, cam_status, cam_fps = cam.snapshot()
        fresh = cam.enabled and (time.time() - res.stamp) < 1.0 and res.tracking
        if fresh and not rc.estop:
            rc.set_command(res.vx, res.vy, res.wz)
            rc.set_sit(res.sit)
            if cam.pop_jump():
                rc.request_jump()
        elif args.keyboard:
            rc.set_command(*(key_cmd if time.time() < key_until else (0, 0, 0)))
            rc.set_sit(key_sit)
            cam.pop_jump()
        else:
            rc.set_command(0, 0, 0)
            cam.pop_jump()

        phys.paused = paused

        if now - last_render > 1 / 40:
            sim_img = sim.render()
            last_render = now

        jc = rc.jump
        jump_txt = "READY" if jc.ready else (f"IN PROGRESS ({jc.state})" if jc.active else f"COOLDOWN {jc.cool_left:.1f}s")
        with sim.lock:
            vx_b, vy_b = sim.body_vel()
            a_ = 1.0 - math.exp(-wall / 0.25)
            sv[0] += a_ * (vx_b - sv[0]); sv[1] += a_ * (vy_b - sv[1])
            z_, tilt_, joints_ = sim.data.qpos[2], sim.tilt_deg(), sim.joint_angles()
        dash.draw(dict(
            sim_img=sim_img, fps=fps, rtf=phys.rtf, paused=paused, estop=rc.estop,
            cam_frame=frame, cam_status=cam_status, cam_error=cam.error, cam_fps=cam_fps, backend=cam.backend, cam_on=cam.enabled,
            gesture=res.name if cam.enabled else "WEBCAM OFF", state=rc.state, dir=rc.walk_dir,
            tracking=bool(fresh), track_txt="ACTIVE" if fresh else ("LOST" if cam.enabled else "OFF"), conf=res.confidence,
            fingers=res.fingers if fresh and res.fingers >= 0 else "-", jump_txt=jump_txt, jump_ready=jc.ready,
            vx=sv[0], vy=sv[1], z=z_, tilt=tilt_, joints=joints_, calib=res.calibrating))
        if args.selftest and time.time() - t_start > args.selftest:
            break
        if time.time() - t_start > 4.0:
            try:
                closed = cv2.getWindowProperty(dash.NAME, cv2.WND_PROP_VISIBLE) < 1
            except cv2.error:
                closed = True
            closed_n = closed_n + 1 if closed else 0
            if closed_n >= 5:
                break

    phys.quit = True
    cam.stop()
    time.sleep(0.05)
    sim.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
