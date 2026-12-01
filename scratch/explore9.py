"""Which unilateral impairment actually changes left/right loading in this model? (applied to the LEFT leg at t=2 s)"""
import sys, numpy as np, mujoco
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker, FSRSensor
from gaitsim.controller import StreamingGaitDetector, BalanceController, BalanceConfig
w = MyoWalker(); BW = w.body_weight_n; m = w.m
METRICS = ("impulse_bws", "stance_s", "peak_bw")
act = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
G = {"plantarflex": ("soleus", "gasmed", "gaslat", "tibpost", "fdl", "fhl", "perlong", "perbrev"),
     "knee_ext": ("vasint", "vaslat", "vasmed", "recfem"),
     "hip_abd_ext": ("glmed1", "glmed2", "glmed3", "glmax1", "glmax2", "glmax3", "glmin1", "glmin2", "glmin3")}
jn = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j) for j in range(m.njnt)]
print("joints:", jn)
g0, b0, damp0 = m.actuator_gainprm[:, 2].copy(), m.actuator_biasprm[:, 2].copy(), m.dof_damping.copy()
def restore():
    m.actuator_gainprm[:, 2] = g0; m.actuator_biasprm[:, 2] = b0; m.dof_damping[:] = damp0
def weaken(group, c, side="l"):
    idx = [i for i, n in enumerate(act) if n.endswith("_" + side) and n[:-2] in G[group]]
    m.actuator_gainprm[idx, 2] = g0[idx] * c; m.actuator_biasprm[idx, 2] = b0[idx] * c
def damp(joint, extra):
    j = jn.index(joint); m.dof_damping[m.jnt_dofadr[j]] = damp0[m.jnt_dofadr[j]] + extra
def run(seed, fn, T=30.0):
    restore(); w.reset(seed); fsr = FSRSensor(8.0, seed)
    det = StreamingGaitDetector(BW); bals = {k: BalanceController(BalanceConfig(metric=k, threshold=1e9)) for k in METRICS}
    for k in range(int(T * 100)):
        if k == 200 and fn: fn()
        f = fsr.read(w.step())
        for st in det.process(f):
            for mm in METRICS: bals[mm].update(dict(st), f["Time"])
        if w.fallen: break
    restore()
    out = f"T={w.time:4.1f} fell={int(w.fallen)} v={np.linalg.norm(w.pelvis_xyz()[:2])/w.time:.2f} |"
    for mm in METRICS:
        si = np.array([x["si"] for x in bals[mm].strides if x["time"] > 6.0])
        out += f" {mm[:7]} {si.mean():+6.1f}±{si.std():4.1f}" if len(si) > 3 else f" {mm[:7]}   n/a     "
    return out
cases = [("healthy", None)]
for g in G:
    for c in (0.5, 0.25, 0.1): cases.append((f"L {g} x{c}", (lambda g=g, c=c: weaken(g, c))))
for j in ("ankle_angle_l", "knee_angle_l", "hip_flexion_l"):
    for e in (5.0, 20.0, 60.0): cases.append((f"L {j} damp+{e:g}", (lambda j=j, e=e: damp(j, e))))
for g in ("plantarflex",):
    for c in (0.5, 0.25): cases.append((f"R {g} x{c}", (lambda g=g, c=c: weaken(g, c, "r"))))
for tag, fn in cases:
    for seed in (0, 4):
        print(f"{tag:28s} seed {seed}: {run(seed, fn)}", flush=True)
