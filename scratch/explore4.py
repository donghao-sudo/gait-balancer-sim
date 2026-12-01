import sys, numpy as np
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker
w = MyoWalker(); BW = w.body_weight_n

def episodes(t, load, thr=20.0, min_gap=0.03, min_dur=0.03):
    on = load > thr
    idx = np.flatnonzero(np.diff(on.astype(int)))
    starts = list(idx[on[idx + 1]] + 1); ends = list(idx[~on[idx + 1]] + 1)
    if on[0]: starts = [0] + starts
    if on[-1]: ends = ends + [len(on)]
    ep = [[t[s], t[min(e, len(t) - 1)], s == 0, e == len(on)] for s, e in zip(starts, ends)]
    raw_n = len(ep)
    merged = []
    for e in ep:
        if merged and e[0] - merged[-1][1] < min_gap: merged[-1][1] = e[1]; merged[-1][3] = e[3]
        else: merged.append(e)
    merged = [e for e in merged if e[1] - e[0] >= min_dur]
    return merged, raw_n

def stats(t, f, t_from):
    out = {}
    for side, cols in (("L", [0, 1]), ("R", [2, 3])):
        load = f[:, cols].sum(1)
        ep, raw_n = episodes(t, load)
        ep = [e for e in ep if e[0] >= t_from and not e[2] and not e[3]]
        dur = np.array([e[1] - e[0] for e in ep]); 
        peak, imp = [], []
        for e in ep:
            m = (t >= e[0]) & (t < e[1]); seg = load[m] / BW
            # peak of 30 ms moving average (ignore 1 kHz impact spikes)
            k = np.ones(30) / 30; peak.append(np.convolve(seg, k, mode="same").max() if len(seg) >= 30 else seg.max()); imp.append(seg.sum() * 0.001)
        out[side] = dict(n=len(ep), raw=raw_n, dur=dur, peak=np.array(peak), imp=np.array(imp), starts=np.array([e[0] for e in ep]))
    return out

def run(seed, side=None, c=1.0, t_on=3.0, T=20.0):
    w.reset(seed)
    for k in range(int(T / w.dt)):
        if side and abs(w.time - t_on) < 1e-9 + w.dt / 2 and w.capacity[side] == 1.0: w.set_capacity(side, c)
        w.step()
        if w.fallen: break
    t, f = w.substep_log()
    return t, f, w.time, w.fallen, np.linalg.norm(w.pelvis_xyz()[:2])

def line(tag, seed, side, c):
    t, f, T, fell, dist = run(seed, side, c)
    s = stats(t, f, 5.0)
    L, R = s["L"], s["R"]
    if L["n"] < 3 or R["n"] < 3:
        print(f"{tag:16s} seed {seed}: T={T:5.1f}s fallen={fell} (too few steps)"); return
    share = f[t >= 5][:, :2].sum() / f[t >= 5].sum()
    si = lambda a, b: 100 * (a - b) / (0.5 * (a + b))
    print(f"{tag:16s} seed {seed}: T={T:5.1f}s fell={int(fell)} v={dist/T:.2f} | steps L/R {L['n']}/{R['n']} (raw eps {L['raw']}/{R['raw']}) | stance s L {L['dur'].mean():.3f}±{L['dur'].std():.3f} R {R['dur'].mean():.3f}±{R['dur'].std():.3f} | peak BW L {L['peak'].mean():.2f}±{L['peak'].std():.2f} R {R['peak'].mean():.2f}±{R['peak'].std():.2f} | impulse BW·s L {L['imp'].mean():.3f} R {R['imp'].mean():.3f} | L share {share:.3f} | SI stance {si(L['dur'].mean(), R['dur'].mean()):+.0f}% peak {si(L['peak'].mean(), R['peak'].mean()):+.0f}% imp {si(L['imp'].mean(), R['imp'].mean()):+.0f}%")

for seed in (0, 1, 4):
    line("healthy", seed, None, 1.0)
for side in ("left", "right"):
    for c in (0.9, 0.8, 0.7, 0.6, 0.5, 0.4):
        for seed in (0, 4):
            line(f"{side} cap {c}", seed, side, c)
