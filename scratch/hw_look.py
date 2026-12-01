import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = "/home/haodong/csci513_final/gait_data_1"
fig, axs = plt.subplots(4, 1, figsize=(15, 12))
for ax, (path, lab) in zip(axs, [(f"{D}/real/normal_1.csv", None), (f"{D}/real/left_longer_1.csv", None), (f"{D}/real/right_heavy_1.csv", None), (f"{D}/generated/data/normal_03.csv", f"{D}/generated/labels/normal_03_events.csv")]):
    d = pd.read_csv(path); t = d.time_ms / 1000; m = t < 12
    for c, col in (("LH", "tab:blue"), ("LF", "tab:cyan"), ("RH", "tab:red"), ("RF", "tab:orange")):
        ax.plot(t[m], d[c][m] * (1 if c[0] == "L" else -1), color=col, lw=1, label=c)
    if lab:
        e = pd.read_csv(lab)
        for _, r in e[e.heel_strike_ms < 12000].iterrows():
            s = 1 if r.foot == "L" else -1
            ax.plot([r.heel_strike_ms / 1000] * 2, [0, s * 4300], "g-", lw=1); ax.plot([r.toe_off_ms / 1000] * 2, [0, s * 4300], "m--", lw=1)
    ax.set_title(path.split("gait_data_1/")[1] + "  (right foot negated)" + ("; green = labelled heel strike, magenta = toe-off" if lab else "")); ax.legend(loc="upper right", ncol=4, fontsize=8); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig("/home/haodong/gait_sim/scratch/hw_look.png", dpi=65)
for f in ("cal_both", "cal_left", "cal_right"):
    d = pd.read_csv(f"{D}/real/{f}.csv"); print(f, d[["LH", "LF", "RH", "RF"]].median().to_dict())
import glob
rows = []
for p in sorted(glob.glob(f"{D}/real/*_[0-9].csv")):
    d = pd.read_csv(p); rows.append([p.split("/")[-1][:-4], len(d), float(np.median(np.diff(d.time_ms))), *[int(d[c].min()) for c in ("LH", "LF", "RH", "RF")], *[int(d[c].max()) for c in ("LH", "LF", "RH", "RF")], int((d.RH == 0).sum()), int((d.LH == 0).sum())])
print(pd.DataFrame(rows, columns=["trial", "n", "dt_ms", "minLH", "minLF", "minRH", "minRF", "maxLH", "maxLF", "maxRH", "maxRF", "RH==0", "LH==0"]).to_string(index=False))
