#dev/creator=tubakhxn
import math
import os
import threading
import numpy as np
import mujoco

JOINTS = ["FR_hip", "FR_thigh", "FR_calf", "FL_hip", "FL_thigh", "FL_calf",
          "RR_hip", "RR_thigh", "RR_calf", "RL_hip", "RL_thigh", "RL_calf"]


class Simulation:
    def __init__(self, cfg, root):
        path = os.path.join(root, cfg["sim"]["scene"])
        self.model = mujoco.MjModel.from_xml_path(path)
        self.data = mujoco.MjData(self.model)
        self.dt = self.model.opt.timestep
        self.rw, self.rh = cfg["sim"]["render_w"], cfg["sim"]["render_h"]
        self.foot_ids = [self.model.geom(n).id for n in ("FR", "FL", "RR", "RL")]
        self.floor_id = self.model.geom("floor").id
        self.trunk_id = self.model.body("trunk").id
        self.home = np.array(self.model.key_ctrl[0]).copy()
        self._renderer = None
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.cam.distance, self.cam.elevation = 1.7, -18.0
        self.cam.lookat[:] = (0, 0, 0.18)
        self._az = 0.0
        self.az_off = 150.0
        self.VIEWS = [("FRONT", 150.0), ("SIDE", 90.0), ("BACK", -25.0), ("FRONT-RIGHT", -150.0)]
        self._view_i = 0
        self.sim_time_ratio = 1.0
        self.lock = threading.RLock()
        self.reset()

    def reset(self):
        with self.lock:
            mujoco.mj_resetDataKeyframe(self.model, self.data, 0)
            self.data.ctrl[:] = self.home
            mujoco.mj_forward(self.model, self.data)
            self._az = math.degrees(self.yaw())

    def step(self, n=1):
        for _ in range(n):
            mujoco.mj_step(self.model, self.data)

    def set_ctrl(self, q):
        lo, hi = self.model.actuator_ctrlrange[:, 0], self.model.actuator_ctrlrange[:, 1]
        self.data.ctrl[:] = np.clip(q, lo, hi)

    def feet_in_contact(self):
        s = set()
        d = self.data
        for i in range(d.ncon):
            c = d.contact[i]
            for f in self.foot_ids:
                if (c.geom1 == f and c.geom2 == self.floor_id) or (c.geom2 == f and c.geom1 == self.floor_id):
                    s.add(f)
        return len(s)

    def yaw(self):
        w, x, y, z = self.data.qpos[3:7]
        return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))

    def tilt_deg(self):
        up = self.data.xmat[self.trunk_id].reshape(3, 3)[2, 2]
        return math.degrees(math.acos(max(-1.0, min(1.0, up))))

    def attitude(self):
        w, x, y, z = self.data.qpos[3:7]
        pitch = math.asin(max(-1.0, min(1.0, 2 * (w * y - z * x))))
        roll = math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
        return roll, pitch, float(self.data.qvel[3]), float(self.data.qvel[4])

    def pos(self):
        return self.data.qpos[:3].copy()

    def body_vel(self):
        yaw = self.yaw()
        vx, vy = self.data.qvel[0], self.data.qvel[1]
        c, s = math.cos(yaw), math.sin(yaw)
        return c * vx + s * vy, -s * vx + c * vy

    def joint_angles(self):
        return self.data.qpos[7:19].copy()

    def render(self):
        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.model, height=self.rh, width=self.rw)
        with self.lock:
            p = self.data.qpos[:3]
            self.cam.lookat[:] = 0.85 * self.cam.lookat + 0.15 * np.array([p[0], p[1], 0.17])
            target = math.degrees(self.yaw())
            diff = (target - self._az + 180) % 360 - 180
            self._az += 0.04 * diff
            self.cam.azimuth = self._az + self.az_off
            self._renderer.update_scene(self.data, camera=self.cam)
        return self._renderer.render()

    def orbit(self, dx, dy):
        self.az_off = (self.az_off - 0.35 * dx) % 360.0
        self.cam.elevation = float(np.clip(self.cam.elevation - 0.3 * dy, -85.0, -2.0))

    def zoom(self, steps):
        self.cam.distance = float(np.clip(self.cam.distance * (0.9 ** steps), 0.7, 5.0))

    def next_view(self):
        self._view_i = (self._view_i + 1) % len(self.VIEWS)
        self.az_off = self.VIEWS[self._view_i][1]
        self.cam.elevation, self.cam.distance = -18.0, 1.7
        return self.VIEWS[self._view_i][0]

    def close(self):
        if self._renderer is not None:
            self._renderer.close()
