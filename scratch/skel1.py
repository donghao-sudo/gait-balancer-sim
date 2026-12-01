import sys, collections, numpy as np, mujoco, pathlib
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker
w = MyoWalker(); m = w.m
N = lambda t, i: mujoco.mj_id2name(m, t, i)
TY = {0: "plane", 1: "hfield", 2: "sphere", 3: "capsule", 4: "ellipsoid", 5: "cylinder", 6: "box", 7: "mesh"}
print("model xml:", getattr(w.u, "model_path", None) or [a for a in dir(w.u) if "path" in a.lower()])
tab = collections.defaultdict(list)
for g in range(m.ngeom):
    key = (int(m.geom_group[g]), TY[int(m.geom_type[g])], bool(m.geom_contype[g] or m.geom_conaffinity[g]))
    tab[key].append((N(mujoco.mjtObj.mjOBJ_GEOM, g), N(mujoco.mjtObj.mjOBJ_BODY, m.geom_bodyid[g]), m.geom_rgba[g].round(2).tolist()))
for key in sorted(tab):
    v = tab[key]
    print(f"group {key[0]} type {key[1]:9s} collides={key[2]}: n={len(v)}  e.g. {[x[0] for x in v[:9]]} rgba {v[0][2]}")
print("nmesh", m.nmesh, "meshes:", [N(mujoco.mjtObj.mjOBJ_MESH, i) for i in range(m.nmesh)][:60])
print("ntendon", m.ntendon, "tendon width", m.tendon_width[:3], "rgba", m.tendon_rgba[0], "nskin", m.nskin, "nsite", m.nsite)
o = mujoco.MjvOption(); print("default geomgroup", list(o.geomgroup), "sitegroup", list(o.sitegroup), "tendongroup", list(o.tendongroup), "TENDON flag", o.flags[mujoco.mjtVisFlag.mjVIS_TENDON], "ACTUATOR", o.flags[mujoco.mjtVisFlag.mjVIS_ACTUATOR], "ACTIVATION", o.flags[mujoco.mjtVisFlag.mjVIS_ACTIVATION])
print("tendon groups", sorted(set(m.tendon_group.tolist())), "site groups", sorted(set(m.site_group.tolist())))
