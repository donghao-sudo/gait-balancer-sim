"""Stand-alone test (does not touch the main pipeline): skeleton + muscle rendering of the same model."""
import sys, numpy as np, mujoco, imageio.v2 as iio
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker
w = MyoWalker(); m, d = w.m, w.d
w.reset(0)
for k in range(650): w.step()
w.render(480, 300)  # initialises renderer, hides room, extends floor
def shot(hide_capsules, tendon_scale=1.0, dist=3.6, flags=()):
    opt = mujoco.MjvOption()
    opt.geomgroup[1] = 0 if hide_capsules else 1
    for f in flags: opt.flags[f] = 1
    tw = m.tendon_width.copy(); m.tendon_width[:] = tw * tendon_scale
    w._cam.distance = dist
    w._renderer.update_scene(d, camera=w._cam, scene_option=opt)
    img = w._renderer.render().copy(); m.tendon_width[:] = tw
    return img
imgs = [shot(False), shot(True), shot(True, 2.0), shot(True, 2.0, 2.8), shot(True, 2.0, 2.8, (mujoco.mjtVisFlag.mjVIS_ACTIVATION,))]
iio.imwrite("scratch/skel_compare.png", np.concatenate(imgs, 1))
print("saved; act range", d.act.min().round(2), d.act.max().round(2))
