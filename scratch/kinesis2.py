"""Is the Kinesis gait heel-to-toe? Contact forces per physics step (150 Hz), split heel / forefoot as in gaitsim."""
import os, sys, numpy as np, torch, mujoco
sys.path.insert(0, os.getcwd()); sys.path.insert(0, "/home/haodong/gait_sim")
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
bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
floor = {g for g in range(m.ngeom) if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) == "floor"}
foot = {bid("calcn_l"): (0, 1, False), bid("toes_l"): (0, 1, True), bid("calcn_r"): (2, 3, False), bid("toes_r"): (2, 3, True)}
buf = np.zeros(6); sub_t, sub_f = [], []
def forces():
    f = np.zeros(4)
    for i in range(d.ncon):
        c = d.contact[i]
        b = m.geom_bodyid[c.geom2] if c.geom1 in floor else (m.geom_bodyid[c.geom1] if c.geom2 in floor else -1)
        ft = foot.get(int(b))
        if ft is None: continue
        mujoco.mj_contactForce(m, d, i, buf)
        if buf[0] <= 0: continue
        if ft[2]: f[ft[0]] += buf[0]
        else:
            x = d.xmat[b].reshape(3, 3)[:, 0] @ (c.pos - d.xpos[b]); f[ft[1] if x < 0.09 else ft[0]] += buf[0]
    return f
_step = mujoco.mj_step
def step_spy(model, data, *a, **k):
    t = data.time; _step(model, data, *a, **k)
    if data is d: sub_t.append(t); sub_f.append(forces())
mujoco.mj_step = step_spy
obs, info = env.reset(); env.stop = False; env.direction = 0
state = agent.preprocess_obs(obs); t0 = d.time
jadr = {s: m.jnt_qposadr[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, f"ankle_angle_{s[0]}")] for s in ("left", "right")}
# rendering: bones + muscles, follow camera
for g in range(m.ngeom):
    if g in floor: m.geom_size[g, :2] = 500.0
opt = mujoco.MjvOption(); opt.geomgroup[1] = 0
ren = mujoco.Renderer(m, 300, 300); cam = mujoco.MjvCamera(); cam.type = mujoco.mjtCamera.mjCAMERA_FREE; cam.distance, cam.elevation, cam.azimuth = 2.9, -8, 90
m.tendon_width[:] *= 2
ank, frames, T = {"left": [], "right": []}, [], 60
with torch.no_grad():
    for t in range(T * 30):
        a = agent.policy_net.select_action(torch.from_numpy(state).to(torch.float32), True)[0].numpy()
        obs, rew, term, trunc, info = env.step(agent.preprocess_actions(a)); state = agent.preprocess_obs(obs)
        for s in ank: ank[s].append((d.time - t0, d.qpos[jadr[s]]))
        if 300 <= t < 345 and t % 3 == 0:
            p = d.xpos[bid("pelvis")]; cam.lookat[:] = (p[0], p[1], 0.8); ren.update_scene(d, camera=cam, scene_option=opt); frames.append(ren.render().copy())
        if term: print("terminated at t=%.2f" % (d.time - t0)); break
t = np.array(sub_t) - t0; f = np.array(sub_f); BW = mujoco.mj_getTotalmass(m) * 9.81
from gaitsim.truth import contact_episodes
print("walked %.1f s, speed %.2f m/s, mean total load %.2f BW, physics dt %.4f" % (t[-1], abs(d.xpos[bid('pelvis')][0] - 0.56) / t[-1], f.sum(1).mean() / BW, t[1] - t[0]))
print("load share: L_fore %.2f L_heel %.2f R_fore %.2f R_heel %.2f | heel share %.2f" % (*(f.sum(0) / f.sum()), f[:, [1, 3]].sum() / f.sum()))
for side, c in (("left", (0, 1)), ("right", (2, 3))):
    load = f[:, c[0]] + f[:, c[1]]
    eps = [e for e in contact_episodes(t, load) if not e[2] and not e[3] and e[0] > 3]
    dur = np.array([e[1] - e[0] for e in eps]); imp = np.array([load[(t >= e[0]) & (t < e[1])].sum() * (t[1] - t[0]) / BW for e in eps])
    first = [f[(t >= e[0]) & (t < e[0] + 0.04)][:, c[1]].sum() > f[(t >= e[0]) & (t < e[0] + 0.04)][:, c[0]].sum() for e in eps]
    A = np.array(ank[side]); ic = [np.degrees(A[np.argmin(np.abs(A[:, 0] - e[0])), 1]) for e in eps]
    peak = np.array([load[(t >= e[0]) & (t < e[1])].max() / BW for e in eps])
    print(f"{side:5s}: steps {len(eps)} stance {dur.mean():.3f}±{dur.std():.3f} s, impulse {imp.mean():.3f}±{imp.std():.3f} BW·s, peak {peak.mean():.2f} BW, heel-first {np.mean(first):.2f}, ankle at contact {np.mean(ic):+.1f} deg, stride {np.diff([e[0] for e in eps]).mean():.3f} s")
import imageio.v2 as iio
iio.imwrite("/home/haodong/gait_sim/scratch/kinesis_strip.png", np.concatenate([np.concatenate(frames[:8], 1), np.concatenate(frames[7:15], 1)], 0))
np.savez("/home/haodong/gait_sim/scratch/kinesis2.npz", t=t, f=f)
