import sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker, CHANNELS
w = MyoWalker(); BW = w.body_weight_n
fig, axs = plt.subplots(4, 1, figsize=(16, 13))
frames = []
for row, (tag, side, c) in enumerate([("healthy", None, 1.0), ("left capacity 0.7 from t=3s", "left", 0.7)]):
    w.reset(0); F = []
    for k in range(1200):
        if side and k == 300: w.set_capacity(side, c)
        F.append(w.step())
        if row == 0 and 600 <= k < 720 and k % 12 == 0: frames.append(w.render(320, 320, azimuth=0))
    t, f = w.substep_log(); f = f / BW
    tt = np.array([x["Time"] for x in F]); ff = np.array([[x[c] for c in CHANNELS] for x in F]) / BW
    for j, (lo, hi) in enumerate([(6, 12)]):
        ax = axs[row * 2]; m = (t >= lo) & (t < hi)
        ax.plot(t[m], f[m, 0] + f[m, 1], "b", lw=0.6, label="left total (1 kHz)"); ax.plot(t[m], -(f[m, 2] + f[m, 3]), "r", lw=0.6, label="right total (1 kHz, negated)")
        ax.set_title(f"{tag}: 1 kHz ground-truth load / BW"); ax.legend(loc="upper right"); ax.set_ylim(-5, 5); ax.grid(alpha=.3)
        ax = axs[row * 2 + 1]; m = (tt >= lo) & (tt < hi)
        for i, cname in enumerate(CHANNELS):
            ax.plot(tt[m], ff[m, i] * (1 if i < 2 else -1), label=cname, lw=1)
        ax.set_title(f"{tag}: 100 Hz channels / BW (right negated)"); ax.legend(loc="upper right", ncol=4); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig("scratch/traces.png", dpi=70)
import imageio.v2 as iio
iio.imwrite("scratch/strip.png", np.concatenate(frames, 1))
print("saved", len(frames))
