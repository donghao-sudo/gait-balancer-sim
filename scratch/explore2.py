import sys, numpy as np, mujoco
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker
w = MyoWalker(); m, d = w.m, w.d
N = lambda t, i: mujoco.mj_id2name(m, t, i)
rec = []  # (t, geom name, x_local, y_local, z_local, fn)
orig = w._contact_forces
def spy():
    buf = np.zeros(6)
    for i in range(d.ncon):
        c = d.contact[i]
        g = c.geom2 if c.geom1 in w._floor else (c.geom1 if c.geom2 in w._floor else None)
        if g is None: continue
        b = int(m.geom_bodyid[g])
        bn = N(mujoco.mjtObj.mjOBJ_BODY, b)
        if not any(s in bn for s in ("calcn", "toes")): 
            rec.append((d.time, bn, 0, 0, 0, -1)); continue
        mujoco.mj_contactForce(m, d, i, buf)
        if buf[0] <= 0: continue
        cb = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "calcn_" + bn[-1])
        loc = d.xmat[cb].reshape(3, 3).T @ (c.pos - d.xpos[cb])
        rec.append((d.time, N(mujoco.mjtObj.mjOBJ_GEOM, g), *loc, buf[0]))
    return orig()
w._contact_forces = spy
w.reset(2)
for k in range(1500): w.step()
import collections
by = collections.defaultdict(list)
for r in rec: by[r[1]].append(r)
print("contacts by geom (count, force share, x_local in calcn frame: min/median/max, y_local median):")
tot = sum(r[5] for r in rec if r[5] > 0)
for g, rs in sorted(by.items()):
    a = np.array([[r[2], r[3], r[4], r[5]] for r in rs])
    print(f"  {g:16s} n={len(rs):6d} force share={a[:,3].clip(0).sum()/tot:5.2f} x=[{a[:,0].min():.3f} {np.median(a[:,0]):.3f} {a[:,0].max():.3f}] y_med={np.median(a[:,1]):.3f}")
# foot pitch: angle of calcn x-axis vs ground at the moment of initial contact
t, f = w.substep_log()
for side, tag, cols in (("left", "l", (0, 1)), ("right", "r", (2, 3))):
    load = f[:, list(cols)].sum(1); on = load > 20
    hs = np.flatnonzero(on[1:] & ~on[:-1]) + 1; to = np.flatnonzero(~on[1:] & on[:-1]) + 1
    print(side, "raw contact onsets:", len(hs), "offsets:", len(to), "| first onset times", t[hs][:8].round(3))
    # raw contact episode durations and gaps
    if len(hs) and len(to):
        to2 = to[to > hs[0]]; n = min(len(hs), len(to2)); dur = t[to2[:n]] - t[hs[:n]]
        gaps = t[hs[1:n]] - t[to2[:n-1]]
        print("   contact durations (s): ", np.sort(dur).round(3)[:6], "... median %.3f max %.3f" % (np.median(dur), dur.max()))
        print("   gaps (s): ", np.sort(gaps).round(3)[:6], "... median %.3f" % np.median(gaps))
print("pelvis speed m/s: %.2f" % (np.linalg.norm(w.pelvis_xyz()[:2]) / w.time))
