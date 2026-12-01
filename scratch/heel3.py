"""Candidate 'ankle spring' setting vs baseline: stability on evaluation seeds and a contact-phase picture."""
import sys, numpy as np, mujoco, imageio.v2 as iio
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker
from gaitsim.truth import ground_truth
w = MyoWalker(); m, d = w.m, w.d
jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
ANK = [jid("ankle_angle_l"), jid("ankle_angle_r")]
def spring(k, ref):
    for j in ANK: m.jnt_stiffness[j] = k; m.qpos_spring[m.jnt_qposadr[j]] = ref
rows = []
for tag, (k, ref) in (("baseline", (0.0, 0.0)), ("ankle spring 100 N·m/rad, rest +20°", (100.0, 0.35))):
    for seed in (0, 4, 5, 6, 7):
        w.reset(seed); spring(k, ref); ang = []; shots = []
        for i in range(6000):
            w.step(); ang.append(d.qpos[m.jnt_qposadr[ANK[0]]])
            if seed == 0 and 1000 <= i < 1100 and i % 2 == 0: shots.append((i, w.render(300, 300)))
            if w.fallen: break
        t, f = w.substep_log(); ev, steps = ground_truth(t, f)
        ls = steps[steps.side == "left"]
        ic = np.degrees([ang[min(int(x * 100), len(ang) - 1)] for x in ls.hs_time])
        print(f"{tag:38s} seed {seed}: T={w.time:4.1f} fell={int(w.fallen)} v={np.linalg.norm(w.pelvis_xyz()[:2])/w.time:.2f} heel share {f[:, [1, 3]].sum()/f.sum():.3f} left ankle at contact {ic.mean():+.1f} deg", flush=True)
        if seed == 0:
            hs = ls.hs_time[(ls.hs_time > 10.0)].iloc[0]; k0 = int(hs * 100)
            pick = [img for i, img in shots if i in (k0 - 4 + (k0 % 2), k0 + (k0 % 2), k0 + 10 + (k0 % 2), k0 + 30 + (k0 % 2))]
            rows.append(np.concatenate(pick[:4], 1))
    spring(0.0, 0.0)
iio.imwrite("scratch/heel_compare.png", np.concatenate(rows, 0)); print("saved", [r.shape for r in rows])
