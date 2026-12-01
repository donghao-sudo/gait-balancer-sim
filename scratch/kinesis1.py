"""First look at the pretrained Kinesis directional-walking policy (run with Kinesis' venv, cwd = Kinesis repo).
The directional task uses no reference motion, so the motion library (which needs the SMPL file) is skipped."""
import os, sys, numpy as np, torch, mujoco
sys.path.insert(0, os.getcwd())
from hydra import compose, initialize_config_dir
from src.env.myolegs_im import MyoLegsIm
def _no_motionlib(self):
    self.motion_lib = None
    self._sampled_motion_ids = np.array([0]); self._motion_start_times = np.zeros(1); self._motion_start_times_offset = np.zeros(1)
MyoLegsIm.setup_motionlib = _no_motionlib
MyoLegsIm.sample_motions = lambda self: None
from src.agents.agent_directional import AgentDirectional
with initialize_config_dir(config_dir=os.path.join(os.getcwd(), "cfg"), version_base=None):
    cfg = compose("config_legs.yaml", overrides=["exp_name=target-reach", "run=eval_run_legs", "learning=directional", "epoch=-1", "run.headless=True", "run.im_eval=False", "no_log=True"])
cfg.output_dir = "data/trained_models/legs/target-reach"
torch.set_default_dtype(torch.float32); np.random.seed(0); torch.manual_seed(0)
agent = AgentDirectional(cfg, torch.float32, torch.device("cpu"), training=True, checkpoint_epoch=-1)
env = agent.env; m, d = env.mj_model, env.mj_data
N = lambda t, i: mujoco.mj_id2name(m, t, i)
print("timestep", m.opt.timestep, "nu", m.nu, "nq", m.nq, "mass %.1f" % mujoco.mj_getTotalmass(m), "obs", env.observation_space.shape, "act", env.action_space.shape)
print("bodies", [N(mujoco.mjtObj.mjOBJ_BODY, i) for i in range(m.nbody)])
print("sensors", [N(mujoco.mjtObj.mjOBJ_SENSOR, i) for i in range(m.nsensor)])
print("foot geoms", [(N(mujoco.mjtObj.mjOBJ_GEOM, g), N(mujoco.mjtObj.mjOBJ_BODY, m.geom_bodyid[g])) for g in range(m.ngeom) if (m.geom_contype[g] or m.geom_conaffinity[g]) and any(s in N(mujoco.mjtObj.mjOBJ_BODY, m.geom_bodyid[g]) for s in ("calcn", "toes", "world"))])
print("geom groups", sorted(set(m.geom_group.tolist())), "ntendon", m.ntendon)
obs, info = env.reset()
env.stop = False; env.direction = 0
state = agent.preprocess_obs(obs)
bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
jadr = {s: m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, f"ankle_angle_{s}")] for s in "lr"}
rows = []; t0 = d.time
with torch.no_grad():
    for t in range(30 * 20):
        a = agent.policy_net.select_action(torch.from_numpy(state).to(torch.float32), True)[0].numpy()
        obs, rew, term, trunc, info = env.step(agent.preprocess_actions(a))
        state = agent.preprocess_obs(obs)
        rows.append([d.time - t0, *d.xpos[bid("pelvis")], d.qpos[jadr["l"]], d.qpos[jadr["r"]], *d.sensordata[:m.nsensor][:4]])
        if term: print("terminated at step", t, "t=%.2f" % (d.time - t0)); break
R = np.array(rows)
print("ran %.1f s; control dt %.4f; pelvis start %s end %s; speed %.2f m/s; pelvis z mean %.2f" % (R[-1, 0], R[1, 0] - R[0, 0], R[0, 1:4].round(2), R[-1, 1:4].round(2), np.linalg.norm(R[-1, 1:3] - R[0, 1:3]) / R[-1, 0], R[:, 3].mean()))
print("ankle angle deg: min %.0f max %.0f" % (np.degrees(R[:, 4].min()), np.degrees(R[:, 4].max())), "| touch sensor means", R[:, 6:10].mean(0).round(1))
np.save("/home/haodong/gait_sim/scratch/kinesis1.npy", R)
