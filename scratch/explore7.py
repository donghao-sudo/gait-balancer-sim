import sys, numpy as np, mujoco, imageio.v2 as iio
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker
w = MyoWalker(); m, d = w.m, w.d
for g in (1, 2): m.geom_rgba[g, 3] = 0.0
m.geom_size[0, :2] = 300.0
print("floor matid", m.geom_matid[0], "texrepeat", m.mat_texrepeat[m.geom_matid[0]] if m.geom_matid[0] >= 0 else None, "texuniform", m.mat_texuniform[m.geom_matid[0]] if m.geom_matid[0] >= 0 else None)
w.reset(0); frames = []
for k in range(1500):
    w.step()
    if k in (100, 108, 116, 124, 132, 1400, 1410, 1420): frames.append(w.render(320, 320, azimuth=0))
iio.imwrite("scratch/strip.png", np.concatenate(frames, 1)); print("saved")
