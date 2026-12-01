import sys, time, numpy as np
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker, CHANNELS
w = MyoWalker()
print("BW %.0f N, dt %.3f, sub_dt %.4f" % (w.body_weight_n, w.dt, w.sub_dt))
# 1. healthy walking, long horizon, several seeds
for seed in range(8):
    w.reset(seed); t0 = time.time()
    for k in range(3000):
        w.step()
        if w.fallen: break
    t, f = w.substep_log(); f = f / w.body_weight_n
    p = w.pelvis_xyz()
    tot = f.sum(1)
    print(f"seed {seed}: {w.time:5.1f}s fallen={w.fallen} pelvis={p.round(2)} wall={time.time()-t0:.0f}s | mean load L={f[:, :2].sum(1).mean():.2f} R={f[:, 2:].sum(1).mean():.2f} total={tot.mean():.2f} BW | channel means {f.mean(0).round(2)} max {f.max(0).round(2)}")
    if seed == 0: np.savez("scratch/healthy_seed0.npz", t=t, f=f)
