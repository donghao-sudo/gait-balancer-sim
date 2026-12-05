"""Learning the monitor's parameters from balanced walking only (parametric STL mining).

baseline: mean heel-down asymmetry of the wearer's normal walking.
c_left:   the tightest threshold such that phi_L = H[0,2](d > c_left) never holds on any window of the
          balanced recordings, i.e. max over windows of min(d), then widened by a margin fixed in
          advance (25 %). c_right likewise with -d.

Only balanced walking is used: the monitor never sees an example of imbalance, so it can be judged
fairly on kinds of imbalance it was not fitted to (the simulator's weak calf, the heavy conditions).
"""

from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple


def valid_values(trace: Sequence[dict], key: str = "a") -> List[float]:
    """Per-stride values after the warm-up strides, in order."""
    return [r[key] for r in trace if not r["warmup"] and r[key] is not None]


def fit_baseline(series: Iterable[Sequence[float]]) -> float:
    vals = [x for s in series for x in s]
    if not vals:
        raise ValueError("no strides to fit the baseline on")
    return sum(vals) / len(vals)


def tightest_thresholds(series: Iterable[Sequence[float]], baseline: float, window: int = 3) -> Tuple[float, float, int]:
    """(c_left, c_right, n_windows) at which no window of the given recordings triggers."""
    best_l = best_r = float("-inf")
    n = 0
    for s in series:
        d = [x - baseline for x in s]
        for i in range(len(d) - window + 1):
            w = d[i:i + window]
            best_l, best_r, n = max(best_l, min(w)), max(best_r, min(-x for x in w)), n + 1
    if n == 0:
        raise ValueError("no complete windows to fit thresholds on")
    return best_l, best_r, n


def fit_thresholds(series: Sequence[Sequence[float]], baseline: float, window: int = 3, margin: float = 0.25,
                   symmetric: bool = True) -> dict:
    """symmetric=True (default) learns one threshold for both feet: balanced means |d| <= c, with c the
    tightest value at which neither formula triggers. symmetric=False learns c_left and c_right
    separately; with few recordings one side can be left almost unconstrained (when no balanced
    window lies entirely on that side of the baseline, its tightest threshold is ~0), which is why
    the symmetric form is the default."""
    tl, tr, n = tightest_thresholds(series, baseline, window)
    if symmetric:
        c = max(tl, tr, 0.0) * (1.0 + margin)
        cl = cr = c
    else:
        cl, cr = max(tl, 0.0) * (1.0 + margin), max(tr, 0.0) * (1.0 + margin)
    return dict(c_left=cl, c_right=cr, tight_left=tl, tight_right=tr, n_windows=n, margin=margin, symmetric=symmetric)
