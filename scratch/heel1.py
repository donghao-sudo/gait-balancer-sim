"""Can a light, training-free tweak turn the forefoot gait into heel-to-toe? Tuning seeds only."""
import sys, numpy as np, mujoco
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker, CHANNELS
from gaitsim.truth import ground_truth
w = MyoWalker(); m, d = w.m, w.d; BW = w.body_weight_n
act = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
ANK = {s: jid(f"ankle_angle_{s[0]}") for s in ("left", "right")}
PF = ("soleus", "gasmed", "gaslat", "tibpost", "fdl", "fhl", "perlong", "perbrev"); DF = ("tibant", "edl", "ehl")
idx = lambda names: [i for i, n in enumerate(act) if n[:-2] in names]
g0, b0, k0, s0 = m.actuator_gainprm[:, 2].copy(), m.actuator_biasprm[:, 2].copy(), m.jnt_stiffness.copy(), m.qpos_spring.copy()
j = ANK["left"]; print("ankle joint range (rad)", m.jnt_range[j].round(2), "stiffness", m.jnt_stiffness[j], "springref", m.qpos_spring[m.jnt_qposadr[j]], "damping", m.dof_damping[m.jnt_dofadr[j]], "| ctrlrange", m.actuator_ctrlrange[0], "action space", w.env.action_space.low[0], w.env.action_space.high[0], "normalize_act", w.u.normalize_act)
def restore():
    m.actuator_gainprm[:, 2] = g0; m.actuator_biasprm[:, 2] = b0; m.jnt_stiffness[:] = k0; m.qpos_spring[:] = s0; w.action_bias[:] = 0
def apply(pf=1.0, df=1.0, k=0.0, ref=0.0, bias_df=0.0, bias_pf=0.0):
    for names, c in ((PF, pf), (DF, df)):
        i = idx(names); m.actuator_gainprm[i, 2] = g0[i] * c; m.actuator_biasprm[i, 2] = b0[i] * c
    for jj in ANK.values():
        m.jnt_stiffness[jj] = k; m.qpos_spring[m.jnt_qposadr[jj]] = ref
    w.action_bias[idx(DF)] = bias_df; w.action_bias[idx(PF)] = bias_pf
def run(seed, T=30.0, **kw):
    restore(); w.reset(seed); apply(**kw)
    ang = {s: [] for s in ANK}
    for k in range(int(T * 100)):
        w.step()
        for s, jj in ANK.items(): ang[s].append(d.qpos[m.jnt_qposadr[jj]])
        if w.fallen: break
    t, f = w.substep_log(); ev, steps = ground_truth(t, f); restore()
    heel_share = f[:, [1, 3]].sum() / max(f.sum(), 1e-9)
    first, at_ic = [], []
    for _, r in steps.iterrows():
        mk = (t >= r.hs_time) & (t < r.hs_time + 0.03)
        c = (0, 1) if r.side == "left" else (2, 3)
        first.append(f[mk][:, c[1]].sum() > f[mk][:, c[0]].sum())
        at_ic.append(np.degrees(ang[r.side][min(int(r.hs_time * 100), len(ang[r.side]) - 1)]))
    L, R = steps[steps.side == "left"].impulse_ns.mean(), steps[steps.side == "right"].impulse_ns.mean()
    return f"T={w.time:4.1f} fell={int(w.fallen)} v={np.linalg.norm(w.pelvis_xyz()[:2])/w.time:.2f} heel share {heel_share:.2f} heel-first steps {np.mean(first) if first else 0:.2f} ankle at contact {np.mean(at_ic) if at_ic else 0:+5.1f} deg (range over gait {np.degrees(np.min(ang['left'])):+.0f}..{np.degrees(np.max(ang['left'])):+.0f}) SI {100*(L-R)/(0.5*(L+R)):+.0f}"
cases = [("baseline", {})]
cases += [(f"calf x{c}", dict(pf=c)) for c in (0.8, 0.65)]
cases += [(f"dorsiflexors x{c}", dict(df=c)) for c in (2.0, 4.0)]
cases += [(f"ankle spring k={k} ref={r:+.2f}", dict(k=k, ref=r)) for k in (20, 60, 150) for r in (0.0, 0.2)]
cases += [(f"bias DF {a:+.1f} PF {b:+.1f}", dict(bias_df=a, bias_pf=b)) for a, b in ((0.3, 0), (0.6, 0), (0.3, -0.2), (0.6, -0.3), (0, -0.3))]
cases += [("spring 60/+0.2 + bias DF+0.3", dict(k=60, ref=0.2, bias_df=0.3)), ("spring 60/+0.2 + calf x0.8", dict(k=60, ref=0.2, pf=0.8))]
for tag, kw in cases:
    for seed in (1, 9):
        print(f"{tag:30s} seed {seed}: {run(seed, **kw)}", flush=True)
