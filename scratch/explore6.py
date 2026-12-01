import sys, numpy as np, mujoco
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker
w = MyoWalker(); m, d = w.m, w.d
N = lambda t, i: mujoco.mj_id2name(m, t, i)
print("bodies:", [(i, N(mujoco.mjtObj.mjOBJ_BODY, i), int(m.body_parentid[i])) for i in range(m.nbody)])
print("world geoms:", [(g, N(mujoco.mjtObj.mjOBJ_GEOM, g), int(m.geom_type[g]), m.geom_size[g].round(1).tolist(), m.geom_pos[g].round(1).tolist(), int(m.geom_group[g])) for g in range(m.ngeom) if m.geom_bodyid[g] == 0])
w.reset(0)
for k in range(300): w.step()
print("pelvis xpos", d.xpos[w._pelvis].round(2), "subtree_com", d.subtree_com[w._pelvis].round(2), "root subtree", d.subtree_com[1].round(2), "qpos[:3]", d.qpos[:3].round(2))
