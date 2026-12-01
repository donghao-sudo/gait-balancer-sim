"""Walker backend using the pretrained KINESIS policy (motion-imitation prior, EPFL, BSD-3).

Same 80-muscle MyoLeg model as `MyoWalker`, but the policy was trained to imitate human motion
capture, so the gait is a normal heel/flat-foot walk instead of the forefoot bounce of the DEP-RL
baseline. We use the "directional" high-level policy, which needs no reference motion at run time:
it is told a heading and walks. Must run in Kinesis' own Python environment:

  cd third_party/Kinesis && MUJOCO_GL=egl .venv/bin/python ../../run_scenarios.py --walker kinesis

Differences that matter for the rest of the pipeline:
  * control runs at 30 Hz (the policy's rate); physics runs at `sim_hz` (default 600 Hz instead of the
    150 Hz the policy was trained at) so that the 100 Hz FSR frame is a whole number of substeps;
  * the policy outputs target muscle lengths; a PD law turns them into activations. That conversion
    uses the *nominal* muscle strength: a weakened muscle is not compensated by the low-level loop.
"""

from __future__ import annotations

import copy
import os
import pathlib
import sys

import mujoco
import numpy as np

from .sim import CHANNELS, SIDES, MyoWalker

KINESIS = pathlib.Path(__file__).resolve().parents[1] / "third_party" / "Kinesis"


class KinesisWalker(MyoWalker):
    side_azimuth = 90.0  # this policy walks along -x

    def __init__(self, heel_split_m: float = 0.09, sim_hz: int = 600, start_noise: float = 0.02, model: str = "legs"):
        os.environ.setdefault("MUJOCO_GL", "egl")
        os.environ.setdefault("WANDB_MODE", "disabled")
        os.chdir(KINESIS)  # Kinesis resolves its data/ and cfg/ paths relative to the working directory
        sys.path.insert(0, str(KINESIS))
        import torch  # noqa: PLC0415
        from hydra import compose, initialize_config_dir  # noqa: PLC0415
        from src.env import myolegs_env as K  # noqa: PLC0415
        from src.env.myolegs_im import MyoLegsIm  # noqa: PLC0415

        # The directional task never reads reference motions, so the motion library (which requires
        # the licence-gated SMPL body model) is not constructed.
        def _no_motionlib(env):
            env.motion_lib = None
            env._sampled_motion_ids = np.array([0])
            env._motion_start_times = np.zeros(1)
            env._motion_start_times_offset = np.zeros(1)

        MyoLegsIm.setup_motionlib = _no_motionlib
        MyoLegsIm.sample_motions = lambda env: None
        from src.agents.agent_directional import AgentDirectional  # noqa: PLC0415

        assert sim_hz % 100 == 0 and sim_hz % 30 == 0, "sim_hz must be a multiple of 300"
        self._ctrl_sub, self._frame_sub = sim_hz // 30, sim_hz // 100
        with initialize_config_dir(config_dir=str(KINESIS / "cfg"), version_base=None):
            cfg = compose(f"config_{model}.yaml", overrides=[
                "exp_name=target-reach", f"run=eval_run_{model}", "learning=directional", "epoch=-1", "run.headless=True",
                "run.im_eval=False", "no_log=True", f"env.sim_timestep_inv={sim_hz}", f"env.control_frequency_inv={self._ctrl_sub}"])
        cfg.output_dir = f"data/trained_models/{model}/target-reach"
        torch.set_default_dtype(torch.float32)
        self._torch, self._K = torch, K
        self.agent = AgentDirectional(cfg, torch.float32, torch.device("cpu"), training=True, checkpoint_epoch=-1)
        # Evaluation mode: otherwise the policy's running observation normaliser keeps updating while
        # it walks, so the policy itself would change slightly from one episode to the next.
        self.agent.policy_net.eval()
        self.env = self.agent.env
        self.m, self.d = self.env.mj_model, self.env.mj_data
        self.m_nominal = copy.copy(self.m)  # what the controller believes the muscles can do
        self.start_noise = start_noise

        m = self.m
        name = lambda t, i: mujoco.mj_id2name(m, t, i)  # noqa: E731
        bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)  # noqa: E731
        self.dt, self.sub_dt = 0.01, float(m.opt.timestep)
        self.body_weight_n = float(mujoco.mj_getTotalmass(m) * 9.81)
        self.heel_split_m = heel_split_m
        self._floor = {g for g in range(m.ngeom) if name(mujoco.mjtObj.mjOBJ_GEOM, g) in ("floor", "terrain")}
        self._foot = {}
        for s, tag in (("left", "l"), ("right", "r")):
            fore, heel = CHANNELS.index(f"{s}_forefoot"), CHANNELS.index(f"{s}_heel")
            self._foot[bid(f"calcn_{tag}")] = (fore, heel, False)
            self._foot[bid(f"toes_{tag}")] = (fore, heel, True)
        self._pelvis = bid("pelvis")
        act = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
        self._muscles = {"left": [i for i, n in enumerate(act) if n.endswith("_l")],
                         "right": [i for i, n in enumerate(act) if n.endswith("_r")]}
        self._f0_gain, self._f0_bias = m.actuator_gainprm[:, 2].copy(), m.actuator_biasprm[:, 2].copy()
        self.capacity = {s: 1.0 for s in SIDES}
        self._buf = np.zeros(6)
        self._sub_t, self._sub_f = [], []
        self._renderer = self._cam = None
        self.fallen, self.obs = False, None

    def reset(self, seed: int = 0):
        np.random.seed(seed)
        self._torch.manual_seed(seed)
        for s in SIDES:
            self.set_capacity(s, 1.0)
        # Kinesis' own reset sets the pose but keeps the previous episode's muscle activations, solver
        # state and walking goal; clear them so a run does not depend on what was simulated before it.
        mujoco.mj_resetData(self.m, self.d)
        self.env.reset_task()
        obs, _ = self.env.reset()
        self.env.stop, self.env.direction = False, 0
        # The task always starts from the same standing pose; a small seeded velocity kick makes
        # runs with different seeds diverge (the policy itself is deterministic).
        rng = np.random.default_rng(seed)
        self.d.qvel[6:] += rng.normal(0.0, self.start_noise, size=self.m.nv - 6)
        mujoco.mj_forward(self.m, self.d)
        self._state = self.agent.preprocess_obs(self.env.compute_observations())
        self._action = self._targets = None
        self._t0 = self.d.time
        self._sub_t, self._sub_f = [], []
        self._n_sub = self.n_steps = 0
        self.fallen = False

    def _control(self):
        torch = self._torch
        if self._action is not None:  # finish the previous 30 Hz control step exactly as env.step() would
            obs, _, terminated, _, _ = self.env.post_physics_step(self._action)
            self._state = self.agent.preprocess_obs(obs)
            self.fallen = self.fallen or bool(terminated)
        with torch.no_grad():
            a = self.agent.policy_net.select_action(torch.from_numpy(self._state).to(torch.float32), True)[0].numpy()
        self._action = self.agent.preprocess_actions(a)
        self.env.curr_power_usage = []
        self._targets = self._K.action_to_target_length(self._action, self.m_nominal)

    def step(self) -> dict:
        """Advance 10 ms. Returns the noise-free 100 Hz force frame (N)."""
        n0 = len(self._sub_f)
        for _ in range(self._frame_sub):
            if self._n_sub % self._ctrl_sub == 0:
                self._control()
            self.d.ctrl[:] = self._K.target_length_to_activation(self._targets, self.d, self.m_nominal)
            t = self.d.time
            mujoco.mj_step(self.m, self.d)  # contacts and constraint forces now describe time t
            self._sub_t.append(t)
            self._sub_f.append(self._contact_forces())
            self._n_sub += 1
        self.n_steps += 1
        f = np.mean(self._sub_f[n0:], axis=0)
        frame = {"Time": round(self.n_steps * self.dt, 4)}
        frame.update({c: float(v) for c, v in zip(CHANNELS, f)})
        return frame
