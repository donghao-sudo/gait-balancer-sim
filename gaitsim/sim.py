"""Shared parts of the 3D musculoskeletal walker (MyoLeg, 80 muscles): plantar force channels,
muscle-strength scaling and rendering. The walking policy itself is in `kinesis_walker.py`.

Per-foot contact forces are read from MuJoCo contacts at every physics substep and split
into heel / forefoot by where the contact point lies along the foot:
  heel      = contacts on the calcaneus body behind `heel_split_m`
  forefoot  = contacts on the calcaneus body in front of it + all contacts on the toes body
The noise-free forces at the physics rate are the ground truth; the 100 Hz FSR frame is their mean
over 10 ms (noise is added by `FSRSensor`, not here).
"""

from __future__ import annotations

import mujoco
import numpy as np

CHANNELS = ["left_forefoot", "left_heel", "right_forefoot", "right_heel"]
SIDES = ("left", "right")


class WalkerBase:
    """Force sensing, strength scaling and rendering. A subclass provides `m`, `d`, `reset()` and `step()`."""

    def _contact_forces(self) -> np.ndarray:
        m, d, f = self.m, self.d, np.zeros(4)
        for i in range(d.ncon):
            c = d.contact[i]
            if c.geom1 in self._floor:
                body = m.geom_bodyid[c.geom2]
            elif c.geom2 in self._floor:
                body = m.geom_bodyid[c.geom1]
            else:
                continue
            foot = self._foot.get(int(body))
            if foot is None:
                continue
            mujoco.mj_contactForce(m, d, i, self._buf)
            fn = self._buf[0]
            if fn <= 0.0:
                continue
            fore, heel, is_toes = foot
            if is_toes:
                f[fore] += fn
            else:
                x_local = d.xmat[body].reshape(3, 3)[:, 0] @ (c.pos - d.xpos[body])
                f[heel if x_local < self.heel_split_m else fore] += fn
        return f

    # ------------------------------------------------------------------ control
    def set_capacity(self, side: str, c: float):
        """Scale the peak isometric force of every muscle of one leg (1.0 = healthy)."""
        idx = self._muscles[side]
        self.m.actuator_gainprm[idx, 2] = self._f0_gain[idx] * c
        self.m.actuator_biasprm[idx, 2] = self._f0_bias[idx] * c
        self.capacity[side] = float(c)

    @property
    def time(self) -> float:
        return self.d.time - self._t0

    def substep_log(self) -> tuple[np.ndarray, np.ndarray]:
        """(t, forces[n, 4]) at the physics rate, noise-free, time relative to reset."""
        return np.asarray(self._sub_t) - self._t0, np.asarray(self._sub_f)

    def pelvis_xyz(self) -> np.ndarray:
        return self.d.xpos[self._pelvis].copy()

    # ------------------------------------------------------------------ rendering
    side_azimuth = 0.0  # camera azimuth that shows this walker from the side

    def render(self, width: int = 640, height: int = 400, azimuth: float | None = None, style: str = "skeleton") -> np.ndarray:
        """Offscreen RGB frame from a camera that follows the pelvis (side view for azimuth 0).

        style="skeleton": bone meshes + the 80 muscle paths, coloured blue (relaxed) to red (active).
        style="mannequin": the tan collision capsules that hide the bones in the stock view.
        Rendering only: both styles are the same model, so contacts and force channels are unchanged.
        """
        if self._renderer is None:
            m = self.m
            # The stock scene is a 17 m room that the walker leaves after ~6 s: hide the room mesh
            # and its decoration (world geoms that are not planes / height fields), extend the floor.
            for g in range(m.ngeom):
                if m.geom_bodyid[g] == 0 and m.geom_type[g] not in (mujoco.mjtGeom.mjGEOM_PLANE, mujoco.mjtGeom.mjGEOM_HFIELD):
                    m.geom_rgba[g, 3] = 0.0
                elif g in self._floor and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_PLANE:
                    m.geom_size[g, :2] = 500.0  # rendering only; planes are infinite for collision
            self._renderer = mujoco.Renderer(m, height, width)
            self._cam = mujoco.MjvCamera()
            self._cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            self._cam.elevation = -8.0
            self._opt = {"skeleton": mujoco.MjvOption(), "mannequin": mujoco.MjvOption()}
            self._opt["skeleton"].geomgroup[1] = 0  # group 1 = collision capsules; bones are group 0
            self._tendon_rgba = m.tendon_rgba.copy()
            self._tendon_width = m.tendon_width.copy()
            self._muscle_tendon = m.actuator_trnid[:, 0].copy()
        m = self.m
        if style == "skeleton":  # tendon colour and width are visual-only model fields
            a = np.clip(self.d.act, 0.0, 1.0)[:, None]
            m.tendon_rgba[self._muscle_tendon, :3] = (1 - a) * np.array([0.35, 0.45, 0.9]) + a * np.array([0.95, 0.15, 0.15])
            m.tendon_width[:] = self._tendon_width * 2.0
        else:
            m.tendon_rgba[:], m.tendon_width[:] = self._tendon_rgba, self._tendon_width
        p = self.d.xpos[self._pelvis]
        self._cam.lookat[:] = (p[0], p[1], 0.8)
        self._cam.azimuth = self.side_azimuth if azimuth is None else azimuth
        self._cam.distance = 2.9 if style == "skeleton" else 3.6
        self._renderer.update_scene(self.d, camera=self._cam, scene_option=self._opt[style])
        return self._renderer.render()

    def close(self):
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None


class FSRSensor:
    """Insole model: additive Gaussian noise per channel, clipped at zero (an FSR cannot read negative)."""

    def __init__(self, noise_n: float = 8.0, seed: int = 0):
        self.noise_n = noise_n
        self.rng = np.random.default_rng(seed)

    def read(self, clean: dict) -> dict:
        out = {"Time": clean["Time"]}
        for c in CHANNELS:
            out[c] = max(0.0, clean[c] + self.rng.normal(0.0, self.noise_n))
        return out
