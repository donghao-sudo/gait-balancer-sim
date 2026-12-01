"""Trunk lean of the Kinesis walker vs commanded speed. args: speed [sim_hz]"""
import sys, numpy as np, mujoco
sys.path.insert(0, "/home/haodong/gait_sim")
from gaitsim.kinesis_walker import KinesisWalker
v = float(sys.argv[1]); model = sys.argv[2] if len(sys.argv) > 2 else "legs"; shift = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0; hz = 600
w = KinesisWalker(model=model); m, d = w.m, w.d
print("torso ipos", m.body_ipos[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "torso")].round(3), "torso mass %.1f" % m.body_mass[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "torso")], "nq", m.nq, "nu", m.nu, flush=True)
bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)
w.reset(1); w.env.speed = np.array([-v, 0, 0])
if shift:
    R = d.xmat[bid("torso")].reshape(3, 3)
    m.body_ipos[bid("torso")] += R.T @ np.array([shift, 0, 0])  # move the trunk centre of mass along world +x (backwards)
    mujoco.mj_setConst(m, d)
R0 = {b: d.xmat[bid(b)].reshape(3, 3).copy() for b in ("torso", "pelvis")}
def lean(b):  # forward lean (deg) relative to the standing start pose; walking direction is -x
    u = d.xmat[bid(b)].reshape(3, 3) @ R0[b].T @ np.array([0, 0, 1.0])
    return np.degrees(np.arctan2(-u[0], u[2]))
L = {"torso": [], "pelvis": []}; img = None
for k in range(3000):
    w.step()
    if k > 800:
        for b in L: L[b].append(lean(b))
    if k == 2000: img = w.render(300, 300).copy()
    if w.fallen: break
t, f = w.substep_log()
print(f"RES {model} com-shift {shift:+.2f} speed cmd {v:.2f}: T={w.time:4.1f} fell={int(w.fallen)} actual v={np.linalg.norm(w.pelvis_xyz()[:2] - [0.56, -1.21])/w.time:.2f} torso lean {np.mean(L['torso']):+5.1f}±{np.std(L['torso']):.1f} deg, pelvis {np.mean(L['pelvis']):+5.1f} deg, heel share {f[:, [1, 3]].sum()/f.sum():.2f}", flush=True)
if img is not None:
    import imageio.v2 as iio; iio.imwrite(f"/home/haodong/gait_sim/scratch/lean_{model}_{shift:+.2f}.png", img)
