"""Event-detection scoring against simulator ground truth."""

from __future__ import annotations

import numpy as np
import pandas as pd


def match(truth: np.ndarray, det: np.ndarray, tol: float):
    """Greedy one-to-one matching of sorted event times within +-tol. Returns (pairs, n_fp, n_fn)."""
    pairs, used = [], np.zeros(len(det), bool)
    for i, t in enumerate(truth):
        if len(det) == 0:
            break
        d = np.abs(det - t)
        d[used] = np.inf
        j = int(np.argmin(d))
        if d[j] <= tol:
            used[j] = True
            pairs.append((i, j))
    return pairs, int((~used).sum()), len(truth) - len(pairs)


def score_events(truth: pd.DataFrame, det: pd.DataFrame, t_min: float, t_max: float, tol: float = 0.05) -> dict:
    """Precision / recall / F1 and timing errors (detected - truth, seconds) per event type."""
    out = {}
    for ev in ("HS", "TO"):
        tp = fp = fn = 0
        err, lat = [], []
        for side in ("left", "right"):
            tr = truth[(truth.event == ev) & (truth.side == side) & truth.Time.between(t_min, t_max)].Time.to_numpy()
            dd = det[(det.event == ev) & (det.side == side) & det.Time.between(t_min, t_max)]
            dt, dec = dd.Time.to_numpy(), dd.decided_at.to_numpy()
            pairs, nfp, nfn = match(tr, dt, tol)
            tp, fp, fn = tp + len(pairs), fp + nfp, fn + nfn
            err += [dt[j] - tr[i] for i, j in pairs]
            lat += [dec[j] - tr[i] for i, j in pairs]
        p, r = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
        out[ev] = dict(tp=tp, fp=fp, fn=fn, precision=p, recall=r, f1=2 * p * r / max(p + r, 1e-12),
                       errors=err, decision_latency=lat)
    return out


def summarize(x, scale: float = 1000.0) -> dict:
    x = np.asarray(x, float) * scale
    if len(x) == 0:
        return dict(n=0)
    return dict(n=int(len(x)), mean=float(x.mean()), sd=float(x.std()), mae=float(np.abs(x).mean()),
                p50=float(np.median(x)), p95=float(np.percentile(x, 95)), max=float(x.max()), min=float(x.min()))
