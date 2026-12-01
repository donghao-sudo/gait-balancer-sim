"""3D musculoskeletal walker (MyoSuite myoLeg, 80 muscles) that produces plantar force data.

Physics runs at 1 kHz, the policy and the simulated FSR insole run at 100 Hz.

Per-foot contact forces are read from MuJoCo contacts at every physics substep and split
into heel / forefoot by where the contact point lies along the foot:
  heel      = contacts on the calcaneus body behind `heel_split_m`
  forefoot  = contacts on the calcaneus body in front of it + all contacts on the toes body
The 1 kHz noise-free forces are the ground truth; the 100 Hz FSR frame is their mean over the
control interval (noise is added by `FSRSensor`, not here).
"""

from __future__ import annotations

import os
import pathlib

import mujoco
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHANNELS = ["left_forefoot", "left_heel", "right_forefoot", "right_heel"]
SIDES = ("left", "right")


class MyoWalker:
    def __init__(self, heel_split_m: float = 0.09):
        os.environ.setdefault("MUJOCO_GL", "egl")
        import deprl  # noqa: PLC0415  (heavy imports kept local)
        from myosuite.utils import gym  # noqa: PLC0415

        self.env = gym.make("myoLegWalk-v0", reset_type="random")
        self.u = self.env.unwrapped
        self.m, self.d = self.u.sim.model.ptr, self.u.sim.data.ptr
        cwd = os.getcwd()
        os.chdir(ROOT)  # deprl downloads / reads ./baselines_DEPRL relative to cwd
        try:
            self.policy = deprl.load_baseline(self.env)
        finally:
            os.chdir(cwd)

        m = self.m
        name = lambda t, i: mujoco.mj_id2name(m, t, i)  # noqa: E731
        self.dt = float(self.u.dt)
        self.sub_dt = float(m.opt.timestep)
        self.body_weight_n = float(mujoco.mj_getTotalmass(m) * 9.81)
        self.heel_split_m = heel_split_m
        self._floor = {g for g in range(m.ngeom) if name(mujoco.mjtObj.mjOBJ_GEOM, g) in ("floor", "terrain")}
        bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)  # noqa: E731
        # body id -> (index of forefoot channel, index of heel channel, is_toes, calcn body id)
        self._foot = {}
        for s, tag in (("left", "l"), ("right", "r")):
            fore, heel = CHANNELS.index(f"{s}_forefoot"), CHANNELS.index(f"{s}_heel")
            self._foot[bid(f"calcn_{tag}")] = (fore, heel, False)
            self._foot[bid(f"toes_{tag}")] = (fore, heel, True)
        self._pelvis = bid("pelvis")
        act = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
        self._muscles = {"left": [i for i, n in enumerate(act) if n.endswith("_l")],
                         "right": [i for i, n in enumerate(act) if n.endswith("_r")]}
        self._f0_gain = m.actuator_gainprm[:, 2].copy()
        self._f0_bias = m.actuator_biasprm[:, 2].copy()
        self.capacity = {"left": 1.0, "right": 1.0}

        # Replace the scene's substep loop so contact forces can be read at every physics step.
        # dm_control's legacy step is (mj_step2, mj_step1) per substep; between the two, d.contact
        # and the constraint forces still belong to the same (pre-integration) instant.
        scene = self.u.sim
        assert m.opt.integrator != mujoco.mjtIntegrator.mjINT_RK4
        scene.advance = self._advance
        assert self.u.robot.sim is scene
        self._buf = np.zeros(6)
        self._sub_t: list[float] = []
        self._sub_f: list[np.ndarray] = []
        self._renderer = None
        self._cam = None
        self.fallen = False
        self.obs = None
        self.action_bias = np.zeros(m.nu)  # added to the policy's muscle excitations (0 = unmodified policy)

    # ------------------------------------------------------------------ physics hooks
    def _advance(self, substeps: int = 1, render: bool = False):
        for _ in range(substeps):
            t = self.d.time
            mujoco.mj_step2(self.m, self.d)
            self._sub_t.append(t)
            self._sub_f.append(self._contact_forces())
            mujoco.mj_step1(self.m, self.d)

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

    def reset(self, seed: int = 0):
        import torch  # noqa: PLC0415

        np.random.seed(seed)
        torch.manual_seed(seed)
        for s in SIDES:
            self.set_capacity(s, 1.0)
        self.u.seed(seed)  # the policy is deterministic; the random initial state is the only randomness
        out = self.env.reset()
        self.obs = out[0] if isinstance(out, tuple) else out
        self._t0 = self.d.time
        self._sub_t, self._sub_f = [], []
        self.fallen = False
        self.n_steps = 0

    @property
    def time(self) -> float:
        return self.d.time - self._t0

    def step(self) -> dict:
        """Advance one 10 ms control step. Returns the noise-free 100 Hz force frame (N)."""
        n0 = len(self._sub_f)
        action = self.policy(self.obs)
        if self.action_bias.any():  # keep the unmodified path bit-identical (no float32 -> float64 promotion)
            action = action + self.action_bias
        out = self.u.step(action)
        self.obs = out[0]
        self.fallen = bool(out[2])
        self.n_steps += 1
        f = np.mean(self._sub_f[n0:], axis=0)
        frame = {"Time": round(self.n_steps * self.dt, 4)}  # timestamp = end of the sampling interval
        frame.update({c: float(v) for c, v in zip(CHANNELS, f)})
        return frame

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
