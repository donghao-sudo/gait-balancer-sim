"""Independent re-check of the monitor and the requirements with rtamt (the course's STL library).

Runs in its own environment (third_party/rtamt-venv, see setup_checks.sh): rtamt's parser runtime
conflicts with the one the walker's environment needs. Only logged traces are read, so nothing here
depends on the simulator.

Per stride trace (time = stride index, warm-up strides removed):
  phi_L = historically[0:2](d > c_L)    must equal the hand-written monitor's rho_L (full windows)
  phi_R = historically[0:2](d < -c_R)   must equal rho_R
  P1 no chattering   G( v -> not once[1:4] v )                       v = vibrate left or right
  P2 justified       G( (vl -> phi_L > 0) and (vr -> phi_R > 0) )
  P3 responsive      G( (full and phi_L > 0 and not once[1:4] v) -> vl )   and the same for the right
  P4 one foot        G( not (vl and vr) )
Per simulator run:
  R1 G(z > 0.7) on the 10 ms pelvis trace; R4 G(|x - h| <= 10) on the strides from 60 s.
A G(...) property holds iff the per-sample robustness of its body is positive everywhere; the
minimum over the trace is its robustness from time 0.
"""

from __future__ import annotations

from typing import Dict, List, Sequence

import rtamt


def _eval(spec_text: str, data: Dict[str, Sequence[float]]) -> List[float]:
    s = rtamt.STLDiscreteTimeSpecification()
    for k in data:
        if k != "time":
            s.declare_var(k, "float")
    s.declare_var("out", "float")
    s.spec = "out = " + spec_text
    s.parse()
    return [v for _, v in s.evaluate({k: list(map(float, v)) if k != "time" else list(v) for k, v in data.items()})]


def check_stride_trace(d: Sequence[float], vib: Sequence[str], rho_l: Sequence, rho_r: Sequence,
                       c_left: float, c_right: float, window: int = 3, gap: int = 4) -> dict:
    """d, vib, rho_l, rho_r per non-warm-up stride, in order. rho_* are the monitor's values (None if the
    window was not full yet)."""
    n = len(d)
    if n < window:  # no complete window: no verdict and no vibration possible (and rtamt 0.2.5 cannot
        return dict(strides=n, too_short=True)  # evaluate a one-sample trace)
    time = list(range(n))
    vl = [1.0 if v == "left" else 0.0 for v in vib]
    vr = [1.0 if v == "right" else 0.0 for v in vib]
    v = [max(a, b) for a, b in zip(vl, vr)]
    full = [1.0 if i >= window - 1 else 0.0 for i in range(n)]
    w = f"[0:{window - 1}]"
    pl = _eval(f"historically{w}(d > {c_left!r})", dict(time=time, d=d))
    pr = _eval(f"historically{w}(d < {-c_right!r})", dict(time=time, d=d))
    diffs = [abs(a - b) for a, b, f in zip(pl, rho_l, full) if f and b is not None] + \
            [abs(a - b) for a, b, f in zip(pr, rho_r, full) if f and b is not None]
    sig = dict(time=time, vl=vl, vr=vr, v=v, pl=pl, pr=pr, full=full)
    g = f"[1:{gap}]"
    props = {
        "P1": f"(v > 0.5) implies not(once{g}(v > 0.5))",
        "P2": "((vl > 0.5) implies (pl > 0)) and ((vr > 0.5) implies (pr > 0))",
        "P3": f"(((full > 0.5) and (pl > 0) and not(once{g}(v > 0.5))) implies (vl > 0.5)) and "
              f"(((full > 0.5) and (pr > 0) and not(once{g}(v > 0.5))) implies (vr > 0.5))",
        "P4": "not((vl > 0.5) and (vr > 0.5))",
    }
    out = dict(strides=n, phi_max_abs_diff=max(diffs) if diffs else 0.0, phi_compared=len(diffs))
    for k, txt in props.items():
        out[k] = min(_eval(txt, sig))
    return out


def check_r1(pelvis_z: Sequence[float]) -> float:
    return min(_eval("z > 0.7", dict(time=list(range(len(pelvis_z))), z=pelvis_z)))


def check_r4(x_late: Sequence[float], healthy: float, band: float = 10.0) -> float:
    if not len(x_late):
        return float("nan")
    x = list(x_late) * 2 if len(x_late) == 1 else list(x_late)  # pointwise formula: duplicating a lone sample is exact
    return min(_eval(f"abs(x - {healthy!r}) <= {band!r}", dict(time=list(range(len(x))), x=x)))


# ------------------------------------------------------------------------------ version 2 (hysteresis)
def check_hysteresis_trace(d: Sequence[float], vib: Sequence[str], active: Sequence[str], rho_l: Sequence, rho_r: Sequence,
                           rho_off_l: Sequence, rho_off_r: Sequence, c_left: float, c_right: float, c_off: float,
                           window: int = 3, off_window: int = 2, gap: int = 4, max_cues: int = 10) -> dict:
    """Version 2 per-stride trace. rtamt recomputes start/stop robustness and the episode state
        active_L = (not phi_off_L) since phi_on_L
    independently of the monitor's own bookkeeping, then checks
        P1 no chattering, P2' vibrate only during that foot's episode, P3' during an episode, once the wait
        is over and fewer than max_cues vibrations so far, vibrate; P4 one foot; P5 never vibrate a foot
        whose stop formula holds; P6 at most max_cues vibrations per episode (counted in Python)."""
    n = len(d)
    if n < window:
        return dict(strides=n, too_short=True)
    time = list(range(n))
    full_on = [1.0 if i >= window - 1 else 0.0 for i in range(n)]
    full_off = [1.0 if i >= off_window - 1 else 0.0 for i in range(n)]
    w_on, w_off, g = f"[0:{window - 1}]", f"[0:{off_window - 1}]", f"[1:{gap}]"
    pl = _eval(f"historically{w_on}(d > {c_left!r})", dict(time=time, d=d))
    pr = _eval(f"historically{w_on}(d < {-c_right!r})", dict(time=time, d=d))
    ql = _eval(f"historically{w_off}(d < {c_off!r})", dict(time=time, d=d))
    qr = _eval(f"historically{w_off}(d > {-c_off!r})", dict(time=time, d=d))
    diffs = [abs(a - b) for a, b, f in zip(pl, rho_l, full_on) if f and b is not None] + \
            [abs(a - b) for a, b, f in zip(pr, rho_r, full_on) if f and b is not None] + \
            [abs(a - b) for a, b, f in zip(ql, rho_off_l, full_off) if f and b is not None] + \
            [abs(a - b) for a, b, f in zip(qr, rho_off_r, full_off) if f and b is not None]
    sig = dict(time=time, pl=pl, pr=pr, ql=ql, qr=qr, fon=full_on, foff=full_off)
    al = _eval("(not((foff > 0.5) and (ql > 0))) since ((fon > 0.5) and (pl > 0))", sig)
    ar = _eval("(not((foff > 0.5) and (qr > 0))) since ((fon > 0.5) and (pr > 0))", sig)
    act_rt = ["left" if x > 0 else ("right" if y > 0 else "") for x, y in zip(al, ar)]
    vl = [1.0 if v == "left" else 0.0 for v in vib]
    vr = [1.0 if v == "right" else 0.0 for v in vib]
    v = [max(a, b) for a, b in zip(vl, vr)]
    # episodes from rtamt's state; vibrations so far in the current episode -> capped (independent of the monitor)
    capped, per_episode, cur, count = [], [], "", 0
    for a, x in zip(act_rt, v):
        if a != cur:
            if cur:
                per_episode.append(count)
            cur, count = a, 0
        capped.append(1.0 if (a and count >= max_cues) else 0.0)
        count += int(x > 0.5 and a != "")
    if cur:
        per_episode.append(count)
    sig.update(vl=vl, vr=vr, v=v, al=al, ar=ar, cap=capped)
    props = {
        "P1": f"(v > 0.5) implies not(once{g}(v > 0.5))",
        "P2": "((vl > 0.5) implies (al > 0)) and ((vr > 0.5) implies (ar > 0))",
        "P3": f"(((al > 0) and not(once{g}(v > 0.5)) and (cap < 0.5)) implies (vl > 0.5)) and "
              f"(((ar > 0) and not(once{g}(v > 0.5)) and (cap < 0.5)) implies (vr > 0.5))",
        "P4": "not((vl > 0.5) and (vr > 0.5))",
        "P5": "(((foff > 0.5) and (ql > 0)) implies not(vl > 0.5)) and (((foff > 0.5) and (qr > 0)) implies not(vr > 0.5))",
    }
    out = dict(strides=n, robustness_max_abs_diff=max(diffs) if diffs else 0.0, robustness_compared=len(diffs),
               episode_state_mismatches=sum(a != b for a, b in zip(act_rt, active)), episodes=len(per_episode),
               P6=float(max_cues - max(per_episode)) + 0.5 if per_episode else 0.5)
    for k, txt in props.items():
        out[k] = min(_eval(txt, sig))
    return out
