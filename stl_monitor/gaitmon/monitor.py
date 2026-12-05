"""The STL gait-imbalance monitor and its cue state machine (pure Python, no numpy: ESP32-portable).

Time is counted in strides. A stride is one left step plus one right step; its value is

    a_k = 100 * (L - R) / ((L + R) / 2)        L, R = heel down times (landing -> heel lift), s
    d_k = a_k - baseline                       baseline = the wearer's own normal walk

so d_k > 0 means the left heel stays down longer than this wearer normally does. Two STL formulas
over the last three strides (past-time "historically"):

    phi_L  =  H[0,2] (d > c_L)        the LEFT foot is overloaded:  vibrate left
    phi_R  =  H[0,2] (d < -c_R)       the RIGHT foot is overloaded: vibrate right

with quantitative robustness rho_L = min over the window of (d - c_L), rho_R = min of (-d - c_R).
rho > 0 means the formula holds; its size sets the vibration strength (3 levels).

Cue state machine (one transition per stride):

    READY --phi_L--> vibrate left,  WAIT(gap)      WAIT(n) --stride--> WAIT(n-1) ... WAIT(0) = READY
    READY --phi_R--> vibrate right, WAIT(gap)

so no foot is vibrated twice within `gap` strides. The LTL properties P1-P4 this machine must keep
are checked on every logged trace by gaitmon/checks.py.

The first `warmup` complete strides are ignored (gait initiation); strides with a missing heel lift
on either foot are skipped (they never enter the window).
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional

from .steps import Step


@dataclass
class MonitorParams:
    baseline: float               # wearer's normal heel-down asymmetry, points
    c_left: float                 # threshold above baseline for phi_L, points
    c_right: float                # threshold below baseline for phi_R, points
    window: int = 3               # strides in the "historically" window
    gap: int = 4                  # strides to wait after a vibration
    warmup: int = 2               # strides ignored at the start

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "MonitorParams":
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


def asymmetry(left: float, right: float) -> float:
    """100 (L - R) / mean(L, R)."""
    return 100.0 * (left - right) / (0.5 * (left + right))


def strength_level(rho: float, c: float) -> int:
    """Vibration strength from robustness: 1 if just past the threshold, 3 if more than c past it."""
    if c <= 0:
        return 3
    return 1 if rho <= 0.5 * c else (2 if rho <= c else 3)


class StrideBuilder:
    """Pairs completed left and right steps into strides (each step is used once)."""

    def __init__(self):
        self.pending: Dict[str, Optional[Step]] = {"left": None, "right": None}

    def add(self, step: Step) -> Optional[dict]:
        self.pending[step.side] = step  # a newer step replaces an unpaired older one of the same foot
        left, right = self.pending["left"], self.pending["right"]
        if left is None or right is None:
            return None
        self.pending = {"left": None, "right": None}
        return dict(t=max(left.t_decided, right.t_decided),
                    heel_l=left.heel_s, heel_r=right.heel_s, stance_l=left.stance_s, stance_r=right.stance_s)


class GaitMonitor:
    """Live monitor. Call `on_step(...)` for every completed step; it returns the foot to vibrate.

    `trace` holds one row per stride (the record the LTL / STL checks run on).
    """

    def __init__(self, params: MonitorParams):
        self.p = params
        self.reset()

    def reset(self):
        self.strides = StrideBuilder()
        self.window: deque = deque(maxlen=self.p.window)
        self.wait = 0
        self.n_valid = 0
        self.trace: List[dict] = []
        self.last_level = 0

    def on_step(self, side: str, t_land: float, t_heel_lift: Optional[float], t_foot_lift: Optional[float],
                t_now: Optional[float] = None) -> Optional[str]:
        """Interface shared by the hardware replay and the simulator. Times in seconds.
        Returns None, "left" or "right": the overloaded foot to vibrate now."""
        times = [x for x in (t_land, t_heel_lift, t_foot_lift, t_now) if x is not None]
        return self.add_step(Step(side, t_land, t_heel_lift, t_foot_lift, max(times)))

    def add_step(self, step: Step) -> Optional[str]:
        s = self.strides.add(step)
        if s is None:
            return None
        if s["heel_l"] is None or s["heel_r"] is None or s["heel_l"] + s["heel_r"] <= 0:
            return None  # skipped stride: missing heel lift
        self.n_valid += 1
        a = asymmetry(s["heel_l"], s["heel_r"])
        stance_a = (asymmetry(s["stance_l"], s["stance_r"])
                    if s["stance_l"] is not None and s["stance_r"] is not None else None)
        row = dict(k=self.n_valid, t=s["t"], heel_l=s["heel_l"], heel_r=s["heel_r"], stance_l=s["stance_l"],
                   stance_r=s["stance_r"], a=a, stance_a=stance_a, warmup=self.n_valid <= self.p.warmup,
                   d=a - self.p.baseline, rho_l=None, rho_r=None, vib="", level=0, wait=self.wait)
        if row["warmup"]:
            self.trace.append(row)
            return None
        self.window.append(row["d"])
        vib = None
        if len(self.window) == self.p.window:
            row["rho_l"] = min(d - self.p.c_left for d in self.window)
            row["rho_r"] = min(-d - self.p.c_right for d in self.window)
        if self.wait > 0:
            self.wait -= 1
        elif row["rho_l"] is not None and row["rho_l"] > 0:
            vib, row["level"] = "left", strength_level(row["rho_l"], self.p.c_left)
        elif row["rho_r"] is not None and row["rho_r"] > 0:
            vib, row["level"] = "right", strength_level(row["rho_r"], self.p.c_right)
        if vib is not None:
            self.wait = self.p.gap
        row["vib"] = vib or ""
        self.last_level = row["level"]
        self.trace.append(row)
        return vib
