"""Version 2 of the monitor: hysteresis (separate start and stop thresholds).

Version 1 (gaitmon/monitor.py) uses one threshold c to decide both when to start vibrating and
when to stop. Falsification showed the cost: a c large enough never to vibrate a healthy walker (R2)
stops vibrating while about 7 points of load asymmetry remain (R4), and a c small enough for R4
vibrates healthy walkers. Version 2 separates the two decisions.

Same stride value as version 1: d = 100 (L - R) / mean(L, R) of the heel-down times, minus baseline.

    start   phi_on_L  = H[0,2](d > c_on)          3 strides in a row overloaded on the left
    stop    phi_off_L = H[0,1](d < c_off)         2 strides in a row back below c_off   (c_off < c_on)
    episode active_L  = (not phi_off_L) S phi_on_L   started and not yet stopped (S = "since")
    vibrate vib_L     = active_L and not once[1:gap] vib and fewer than max_cues vibrations this episode

and the mirror image for the right foot (d < -c_on to start, d > -c_off to stop). An episode keeps
vibrating the overloaded foot every `gap` strides until the walk is back inside c_off, even if a
single stride dips inside c_on. `max_cues` caps the vibrations per episode so the device never nags
without end (a real wearer may not respond); after the cap it stays quiet until the episode ends.

Strength levels: from the start robustness while phi_on holds (as in version 1), level 1 (a gentle
reminder) when an episode continues without phi_on holding.
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
from typing import List, Optional

from .monitor import StrideBuilder, asymmetry, strength_level
from .steps import Step


@dataclass
class HysteresisParams:
    baseline: float               # wearer's normal heel-down asymmetry, points
    c_left: float                 # start threshold (c_on) for the left foot, points
    c_right: float                # start threshold (c_on) for the right foot, points
    c_off: float                  # stop threshold, points (0 <= c_off < c_on)
    window: int = 3               # strides in the start window
    off_window: int = 2           # strides in the stop window
    gap: int = 4                  # strides to wait after a vibration
    warmup: int = 2               # strides ignored at the start
    max_cues: int = 10            # vibrations per episode at most

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "HysteresisParams":
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


class HysteresisMonitor:
    """Same interface as version 1's GaitMonitor: call `on_step(...)` for every completed step; it returns
    the foot to vibrate (None, "left" or "right"). `trace` has one row per stride."""

    def __init__(self, params: HysteresisParams):
        self.p = params
        self.reset()

    def reset(self):
        self.strides = StrideBuilder()
        self.on_window: deque = deque(maxlen=self.p.window)
        self.off_window: deque = deque(maxlen=self.p.off_window)
        self.wait = 0
        self.n_valid = 0
        self.active: Optional[str] = None
        self.episode = 0
        self.cues = 0
        self.trace: List[dict] = []
        self.last_level = 0

    def on_step(self, side: str, t_land: float, t_heel_lift: Optional[float], t_foot_lift: Optional[float],
                t_now: Optional[float] = None) -> Optional[str]:
        times = [x for x in (t_land, t_heel_lift, t_foot_lift, t_now) if x is not None]
        return self.add_step(Step(side, t_land, t_heel_lift, t_foot_lift, max(times)))

    def add_step(self, step: Step) -> Optional[str]:
        s = self.strides.add(step)
        if s is None:
            return None
        if s["heel_l"] is None or s["heel_r"] is None or s["heel_l"] + s["heel_r"] <= 0:
            return None  # skipped stride: missing heel lift
        self.n_valid += 1
        p = self.p
        a = asymmetry(s["heel_l"], s["heel_r"])
        stance_a = (asymmetry(s["stance_l"], s["stance_r"])
                    if s["stance_l"] is not None and s["stance_r"] is not None else None)
        row = dict(k=self.n_valid, t=s["t"], heel_l=s["heel_l"], heel_r=s["heel_r"], stance_l=s["stance_l"],
                   stance_r=s["stance_r"], a=a, stance_a=stance_a, warmup=self.n_valid <= p.warmup,
                   d=a - p.baseline, rho_l=None, rho_r=None, rho_off_l=None, rho_off_r=None,
                   active="", episode=0, cues=0, capped=False, vib="", level=0, wait=self.wait)
        if row["warmup"]:
            self.trace.append(row)
            return None
        d = row["d"]
        self.on_window.append(d)
        self.off_window.append(d)
        if len(self.on_window) == p.window:
            row["rho_l"] = min(x - p.c_left for x in self.on_window)       # phi_on_L robustness
            row["rho_r"] = min(-x - p.c_right for x in self.on_window)     # phi_on_R
        if len(self.off_window) == p.off_window:
            row["rho_off_l"] = min(p.c_off - x for x in self.off_window)   # phi_off_L: d < c_off
            row["rho_off_r"] = min(x + p.c_off for x in self.off_window)   # phi_off_R: d > -c_off
        on = {"left": row["rho_l"] is not None and row["rho_l"] > 0, "right": row["rho_r"] is not None and row["rho_r"] > 0}
        off = {"left": row["rho_off_l"] is not None and row["rho_off_l"] > 0,
               "right": row["rho_off_r"] is not None and row["rho_off_r"] > 0}
        # episode state: active = (not phi_off) since phi_on, per foot (the two cannot hold at once)
        for foot in ("left", "right"):
            if on[foot]:
                if self.active != foot:
                    self.active, self.episode, self.cues = foot, self.episode + 1, 0
            elif self.active == foot and off[foot]:
                self.active = None
        capped = self.active is not None and self.cues >= p.max_cues
        vib = None
        if self.wait > 0:
            self.wait -= 1
        elif self.active is not None and not capped:
            vib = self.active
            rho_on = row["rho_l"] if vib == "left" else row["rho_r"]
            c_on = p.c_left if vib == "left" else p.c_right
            row["level"] = strength_level(rho_on, c_on) if rho_on is not None and rho_on > 0 else 1
            self.cues += 1
            self.wait = p.gap
        row.update(active=self.active or "", episode=self.episode if self.active else 0, cues=self.cues if self.active else 0,
                   capped=capped, vib=vib or "")
        self.last_level = row["level"]
        self.trace.append(row)
        return vib
