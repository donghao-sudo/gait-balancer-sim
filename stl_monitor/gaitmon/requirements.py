"""System-level requirements R1-R4 for a closed-loop simulator run, with quantitative robustness.

They are evaluated on the simulator's own data (pelvis height and noise-free ground-truth steps),
never on the monitor's estimates, so the monitor is not marking its own homework.

    R1  never falls:           G (z_pelvis > 0.7 m)                       rho = min z - 0.7
    R2  healthy walker never   G (not vib)   at calf strength 1.0         rho = -max over strides of
        vibrates:                                                          max(rho_L, rho_R)
                                                                           (how close it came to vibrating)
    R3  never vibrates the     G (vib -> vib_foot != weak foot)           Boolean (+1 / -1)
        weak foot:
    R4  the walk settles:      G[60 s, end] |x - h| <= 10                  rho = min over strides of
                                                                           10 - |x - h|
        x = 5-stride rolling mean of the ground-truth load asymmetry 100 (L - R) / mean of the
        per-step load impulse; h = the same quantity on the healthy walker (calibration runs).
        A run that falls has not settled: rho_4 = -10 (one band width), whatever happened before.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

FALL_Z = 0.7
SETTLE_FROM_S = 60.0
SETTLE_BAND = 10.0
ROLL = 5


def stride_load_asymmetry(steps: Sequence[dict]) -> List[tuple]:
    """Pair ground-truth steps (dicts with side, to_time, impulse_ns) into strides, in completion order.
    Returns [(t, asymmetry)] with t the completion time of the later step."""
    pending: Dict[str, Optional[dict]] = {"left": None, "right": None}
    out = []
    for s in sorted(steps, key=lambda x: x["to_time"]):
        pending[s["side"]] = s
        left, right = pending["left"], pending["right"]
        if left is not None and right is not None:
            l, r = left["impulse_ns"], right["impulse_ns"]
            out.append((max(left["to_time"], right["to_time"]), 100.0 * (l - r) / (0.5 * (l + r))))
            pending = {"left": None, "right": None}
    return out


def rolling(values: Sequence[float], n: int = ROLL) -> List[float]:
    return [sum(values[max(0, i - n + 1):i + 1]) / len(values[max(0, i - n + 1):i + 1]) for i in range(len(values))]


def r1(pelvis_z: Sequence[float]) -> float:
    return min(pelvis_z) - FALL_Z


def r2(trace: Sequence[dict]) -> float:
    rhos = [max(r["rho_l"], r["rho_r"]) for r in trace if r.get("rho_l") is not None and r.get("rho_r") is not None]
    return -max(rhos) if rhos else float("inf")


def r3(vibrations: Sequence[dict], weak_side: str) -> float:
    return -1.0 if any(v["foot"] == weak_side for v in vibrations) else 1.0


def r4(gt_steps: Sequence[dict], healthy: float, fell: bool, t_from: float = SETTLE_FROM_S,
       band: float = SETTLE_BAND, roll: int = ROLL) -> Dict[str, object]:
    strides = stride_load_asymmetry(gt_steps)
    t = [s[0] for s in strides]
    x = rolling([s[1] for s in strides], roll)
    late = [(ti, xi) for ti, xi in zip(t, x) if ti >= t_from]
    if fell or not late:
        rho = -band
    else:
        rho = min(band - abs(xi - healthy) for _, xi in late)
    final = x[-1] if x else float("nan")
    return dict(rho=rho, final_rolling_asymmetry=final, n_strides=len(strides), signal=list(zip(t, x)))
