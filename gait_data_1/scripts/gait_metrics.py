"""Step detection and per-trial gait metrics for the FSR insole data.

Usage:
    python3 gait_metrics.py ../real/normal_*.csv
    python3 gait_metrics.py ../generated/data/*.csv --out metrics.csv

Works on both the real and the generated files (same format: time_ms,LH,LF,RH,RF @ 50 Hz).
"""
import argparse, os
import numpy as np
import pandas as pd

# Single-leg standing calibration from the real recordings (cal_left.csv LF, cal_right.csv RF)
CAL = {"LF": 3061, "RF": 2998}


def repair_dropouts(d, ctx=800):
    """Heel sensors sometimes lose contact and read exactly 0 for 1 sample to ~1 s.
    A heel that really unloads decays gradually to 0; a jump straight from load (> ctx)
    to 0 is a dropout. Hold the last good value through it."""
    d = d.copy()
    for c in ["LH", "RH"]:
        x = d[c].to_numpy().astype(float)
        i, n = 0, len(x)
        while i < n:
            if x[i] == 0:
                j = i
                while j < n and x[j] == 0:
                    j += 1
                if i > 0 and x[i - 1] > ctx:
                    x[i:j] = x[i - 1]
                i = j
            else:
                i += 1
        d[c] = x.astype(int)
    return d


def heel_strikes(heel, t):
    """Heel strike = heel reaches >= 3000 after rising >= 1500 within 3 samples (60 ms).
    Robust to sensors that rest at 100-2000 counts while the foot is in the air."""
    idx, i = [], 3
    while i < len(heel):
        if heel[i] >= 3000 and heel[i - 3:i].min() <= heel[i] - 1500 and (not idx or t[i] - t[idx[-1]] >= 500):
            idx.append(i)
            i += 10
        else:
            i += 1
    return idx


def strikes_and_toeoffs(heel, fore, t):
    """Toe-off = after the forefoot peak (before the next heel strike), the first sample where
    the forefoot has fallen 80% of the way from the peak to its swing minimum."""
    idx = heel_strikes(heel, t)
    hs, to = [], []
    for k, a in enumerate(idx):
        b = idx[k + 1] if k + 1 < len(idx) else len(heel)
        w = fore[a:b]
        if len(w) < 10:
            continue
        p = int(np.argmax(w)); m = w[p:].min()
        below = w[p:] < m + 0.2 * (w[p] - m)
        if not below.any() or (k + 1 == len(idx) and m > 0.5 * w[p]):
            continue                                   # last step cut off by end of file
        hs.append(t[a]); to.append(t[a + p + int(np.argmax(below))])
    return np.array(hs), np.array(to)


def metrics(path):
    d = repair_dropouts(pd.read_csv(path)); t = d.time_ms.to_numpy()
    name = os.path.basename(path)[:-4]
    out = {"trial": name, "condition": name.rsplit("_", 1)[0], "dur_s": t[-1] / 1000}
    hs = {}
    for s, h, f in [("L", "LH", "LF"), ("R", "RH", "RF")]:
        hs[s], to = strikes_and_toeoffs(d[h].to_numpy(), d[f].to_numpy(), t)
        st = to - hs[s]; st = st[(st > 300) & (st < 4000)]
        out[f"steps_{s}"] = len(hs[s])
        out[f"stance_{s}_ms"] = np.median(st) if len(st) else np.nan
        fore = d[f][d[f] > 700]                         # forefoot while loaded
        out[f"fore_{s}"] = fore.mean()
        out[f"fore_{s}_pctBW"] = 100 * fore.mean() / CAL[f]
    strides = np.r_[np.diff(hs["L"]), np.diff(hs["R"])]
    out["stride_ms"] = np.median(strides[strides < 4000])
    out["stanceFrac_L"] = out["stance_L_ms"] / out["stride_ms"]
    out["stanceFrac_R"] = out["stance_R_ms"] / out["stride_ms"]
    out["stance_ratio_L_R"] = out["stance_L_ms"] / out["stance_R_ms"]
    ph = []
    for a, b in zip(hs["L"][:-1], hs["L"][1:]):
        r = hs["R"][(hs["R"] > a) & (hs["R"] < b)]
        if len(r) == 1 and b - a < 4000:
            ph.append((r[0] - a) / (b - a))
    out["phase_R"] = np.median(ph) if ph else np.nan   # 0.5 = right heel exactly mid-way
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out")
    a = ap.parse_args()
    files = [f for f in sorted(a.files) if not os.path.basename(f).startswith("cal_")]
    df = pd.DataFrame([metrics(f) for f in files]).round(3)
    pd.set_option("display.width", 250)
    print(df.set_index("trial").to_string())
    if a.out:
        df.to_csv(a.out, index=False)
