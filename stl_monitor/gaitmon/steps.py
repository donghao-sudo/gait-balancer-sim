"""Live step detection: landing, heel lift and foot lift, one sample at a time (no look-ahead).

Each detector returns a `Step` once all three events of a step are known (or a timeout passed).

Hardware insole (`HwStepDetector`, 50 Hz raw ESP32 counts 0-4095), rules from
gait_data_1/scripts/gait_metrics.py made live:
  * loose wire: a heel reading that jumps from a loaded value (> 800) straight to 0 is a dropout;
    the last good value is held until the reading comes back;
  * landing: the heel reaches >= 3000 after rising by >= 1500 within the previous 5 samples (100 ms),
    at least 0.5 s after the previous landing of that foot. (gait_metrics uses 3 samples; some heels
    rise over 100-140 ms and were missed. Scored on the generated labels: 96.4 % -> 97.6 % found.);
  * heel lift: the heel reading falls back below 3000. A heel that lifts again within 0.1 s of
    landing was a bounce, not a landing, and is ignored;
  * foot lift: the forefoot falls to within 20 % of the way down from this step's peak to the
    lowest reading of that foot's PREVIOUS swing (the live stand-in for gait_metrics' rule, which
    uses the next swing's minimum and so needs the future). Sensors that rest at 100-2000 counts
    in the air are handled because the level is relative to that foot's own swing reading.
    Some steps dip in mid-stance before push-off; a provisional foot lift is withdrawn if the
    forefoot climbs back above 40 % while the heel is still down. A step is only reported once the
    heel has lifted too, so this stays live (no look-ahead).

Simulator (`SimStepDetector`, 100 Hz noisy forces in newtons) uses force thresholds with hysteresis.
It is the minimal stand-in for the simulator connection the original developer owns (see
stl_monitor/docs/v1_single_threshold.md); it produces the same `Step` events, so the monitor code is the same in both worlds.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import List, Optional

INF = float("inf")


@dataclass
class Step:
    side: str                     # "left" or "right"
    t_land: float                 # s
    t_heel_lift: Optional[float]  # s, None if not detected
    t_foot_lift: Optional[float]  # s, None if not detected
    t_decided: float              # s, when the detector emitted the step

    @property
    def heel_s(self) -> Optional[float]:
        """Heel down time: landing -> heel lift."""
        return None if self.t_heel_lift is None else self.t_heel_lift - self.t_land

    @property
    def stance_s(self) -> Optional[float]:
        """Stance time: landing -> foot lift."""
        return None if self.t_foot_lift is None else self.t_foot_lift - self.t_land


def _cross(t0: Optional[float], x0: Optional[float], t1: float, x1: float, level: float) -> float:
    """Time at which the line from (t0, x0) to (t1, x1) crosses `level` (t1 if not interpolable)."""
    if t0 is None or x0 is None or x0 == x1:
        return t1
    a = (level - x0) / (x1 - x0)
    return t1 if not 0.0 <= a <= 1.0 else t0 + a * (t1 - t0)


# ---------------------------------------------------------------------------------------- hardware
@dataclass
class HwParams:
    land_level: float = 3000.0      # heel counts that mean "loaded"
    land_rise: float = 1500.0       # minimum rise within the look-back
    land_lookback: int = 5          # samples (100 ms at 50 Hz)
    min_land_gap_s: float = 0.5     # between landings of the same foot
    heel_lift_level: float = 3000.0
    min_heel_down_s: float = 0.10   # shorter heel contacts are bounces
    toe_frac: float = 0.20          # foot lift at 20 % of the way from swing reading to step peak
    rearm_frac: float = 0.40        # ... withdrawn if the forefoot climbs back above 40 % (heel still down)
    min_fore_amp: float = 300.0     # forefoot must rise this much above its swing reading first
    max_stance_s: float = 3.0       # give up on a step after this long
    dropout_ctx: float = 800.0      # a jump from above this straight to 0 is a dropout


class _HwFoot:
    def __init__(self, side: str, p: HwParams):
        self.side, self.p = side, p
        self.hist: deque = deque(maxlen=p.land_lookback)
        self.prev_t: Optional[float] = None
        self.prev_h: Optional[float] = None
        self.prev_f: Optional[float] = None
        self.in_stance = False
        self.swing_min = INF
        self.last_land = -INF
        self.t_land = self.t_hl = self.t_fl = None
        self.base = self.peak = 0.0

    def update(self, t: float, heel_raw: float, fore: float) -> Optional[Step]:
        p = self.p
        h = self.prev_h if (heel_raw == 0 and self.prev_h is not None and self.prev_h > p.dropout_ctx) else float(heel_raw)
        out = None
        if not self.in_stance:
            self.swing_min = min(self.swing_min, fore)
            rose = len(self.hist) == p.land_lookback and min(self.hist) <= h - p.land_rise
            if h >= p.land_level and rose and t - self.last_land >= p.min_land_gap_s:
                self.in_stance = True
                self.t_land = _cross(self.prev_t, self.prev_h, t, h, p.land_level)
                self.t_hl = self.t_fl = None
                self.base = self.swing_min if self.swing_min < INF else fore
                self.peak = fore
        else:
            self.peak = max(self.peak, fore)
            if self.t_hl is None and h < p.heel_lift_level:
                t_hl = _cross(self.prev_t, self.prev_h, t, h, p.heel_lift_level)
                if t_hl - self.t_land < p.min_heel_down_s and self.t_fl is None:
                    self.in_stance = False  # bounce: forget this landing, keep the swing reading
                else:
                    self.t_hl = t_hl
            amp = self.peak - self.base
            if self.in_stance and self.t_fl is not None and self.t_hl is None and fore > self.base + p.rearm_frac * amp:
                self.t_fl = None  # that was a mid-stance dip, not the foot leaving the ground
            if self.in_stance and self.t_fl is None and amp >= p.min_fore_amp:
                level = self.base + p.toe_frac * amp
                if fore <= level:
                    self.t_fl = _cross(self.prev_t, self.prev_f, t, fore, level)
            timed_out = self.in_stance and t - self.t_land > p.max_stance_s
            if self.in_stance and ((self.t_hl is not None and self.t_fl is not None) or timed_out):
                out = Step(self.side, self.t_land, self.t_hl, self.t_fl, t)
                self.in_stance = False
                self.last_land = self.t_land
                self.swing_min = fore
        self.hist.append(h)
        self.prev_t, self.prev_h, self.prev_f = t, h, fore
        return out

    def flush(self) -> Optional[Step]:
        """The step in progress when the recording ends (incomplete), for scoring only."""
        if not self.in_stance:
            return None
        self.in_stance = False
        return Step(self.side, self.t_land, self.t_hl, self.t_fl, self.prev_t)


class HwStepDetector:
    """Feed `update(t_s, LH, LF, RH, RF)` once per insole sample; returns the steps completed now."""

    def __init__(self, params: Optional[HwParams] = None):
        p = params or HwParams()
        self.feet = {"left": _HwFoot("left", p), "right": _HwFoot("right", p)}

    def update(self, t: float, lh: float, lf: float, rh: float, rf: float) -> List[Step]:
        out = []
        for side, h, f in (("left", lh, lf), ("right", rh, rf)):
            s = self.feet[side].update(t, h, f)
            if s is not None:
                out.append(s)
        return out

    def flush(self) -> List[Step]:
        """Steps still in progress when the recording ends (incomplete), for scoring only."""
        return [s for s in (f.flush() for f in self.feet.values()) if s is not None]


# --------------------------------------------------------------------------------------- simulator
@dataclass
class SimParams:
    on_n: float = 60.0              # foot load (heel + forefoot) that means landed
    off_n: float = 30.0             # foot load below which the foot has lifted
    heel_on_n: float = 50.0         # heel force that means the heel is down
    heel_off_n: float = 30.0        # heel force below which the heel has lifted
    bounce_s: float = 0.10          # a foot or heel that comes back down within this was a bounce
    min_land_gap_s: float = 0.30
    min_stance_s: float = 0.15      # shorter contacts are not steps
    max_stance_s: float = 3.0


class _SimFoot:
    """Landing when the foot load passes on_n. Heel lift is the LAST time the heel drops below
    heel_off_n before the foot lifts (the simulated heel can lose contact for a moment after impact;
    a heel that comes back down withdraws the earlier heel lift). Foot lift is confirmed only after the
    load has stayed below off_n for bounce_s (the same 0.1 s bounce rule as gaitsim/truth.py), so a
    step is reported 0.1 s after the foot leaves the ground."""

    def __init__(self, side: str, p: SimParams):
        self.side, self.p = side, p
        self.prev_t: Optional[float] = None
        self.prev_load: Optional[float] = None
        self.prev_heel: Optional[float] = None
        self.in_stance = False
        self.last_land = -INF
        self.t_land = self.t_hl = self.t_off = None
        self.heel_on = False

    def update(self, t: float, heel: float, fore: float) -> Optional[Step]:
        p, load = self.p, heel + fore
        out = None
        if not self.in_stance:
            if load > p.on_n and t - self.last_land >= p.min_land_gap_s:
                self.in_stance, self.heel_on = True, False
                self.t_land = _cross(self.prev_t, self.prev_load, t, load, p.on_n)
                self.t_hl = self.t_off = None
        else:
            if heel > p.heel_on_n:
                self.heel_on, self.t_hl = True, None
            elif self.heel_on and self.t_hl is None and heel < p.heel_off_n:
                self.t_hl = _cross(self.prev_t, self.prev_heel, t, heel, p.heel_off_n)
            if self.t_off is None:
                if load < p.off_n:
                    self.t_off = _cross(self.prev_t, self.prev_load, t, load, p.off_n)
            elif load > p.on_n:
                self.t_off = None  # the foot came back down: a bounce, same stance
            if self.t_off is not None and t - self.t_off >= p.bounce_s:
                if self.t_off - self.t_land >= p.min_stance_s:
                    t_hl = self.t_hl if self.t_hl is not None else (self.t_off if self.heel_on else None)
                    out = Step(self.side, self.t_land, t_hl, self.t_off, t)
                    self.last_land = self.t_land
                self.in_stance = False
            elif t - self.t_land > p.max_stance_s:
                out = Step(self.side, self.t_land, self.t_hl, None, t)
                self.in_stance, self.last_land = False, self.t_land
        self.prev_t, self.prev_load, self.prev_heel = t, load, heel
        return out


class SimStepDetector:
    """Feed one simulator insole frame {"Time", "left_heel", ...} (N) per call; returns completed steps."""

    def __init__(self, params: Optional[SimParams] = None):
        p = params or SimParams()
        self.feet = {"left": _SimFoot("left", p), "right": _SimFoot("right", p)}

    def update(self, frame: dict) -> List[Step]:
        out = []
        for side in ("left", "right"):
            s = self.feet[side].update(frame["Time"], frame[f"{side}_heel"], frame[f"{side}_forefoot"])
            if s is not None:
                out.append(s)
        return out
