"""Streaming gait-event detector and balance controller. Frame-by-frame, causal, no future data.

Fixes over the first scripted demo:
  * swing-phase precondition: a stance only counts if the detector first saw that foot unloaded,
    so a recording that starts mid-stance does not produce a bogus half step;
  * warm-up: the first strides are measured but never trigger feedback;
  * consumed flag: every step takes part in exactly one left/right comparison (one per stride);
  * evidence gating: after a cue, a new cue needs a stride that started after the cue could have
    had any effect, so one bad stride is not reported twice.
"""

from __future__ import annotations

import dataclasses

import numpy as np
from scipy.signal import butter

from .sim import CHANNELS, SIDES


@dataclasses.dataclass
class DetectorConfig:
    fs: float = 100.0
    cutoff_hz: float = 12.0  # causal 2nd-order Butterworth low-pass per channel
    on_bw: float = 0.05  # stance starts when foot load rises above this fraction of body weight
    off_bw: float = 0.03  # ... and ends when it stays below this
    off_confirm_s: float = 0.08  # load must stay low this long before toe-off is accepted (bounce guard)
    min_swing_s: float = 0.10  # unloaded time required before the first stance may be counted
    min_stance_s: float = 0.15


class StreamingGaitDetector:
    def __init__(self, body_weight_n: float, cfg: DetectorConfig | None = None):
        self.cfg = cfg or DetectorConfig()
        self.bw = body_weight_n
        self.dt = 1.0 / self.cfg.fs
        self.b, self.a = butter(2, self.cfg.cutoff_hz / (0.5 * self.cfg.fs), btype="low")
        self._z = {c: np.zeros(2) for c in CHANNELS}  # direct-form II transposed state per channel
        # state: "unknown" until the foot has been seen unloaded for min_swing_s
        self._st = {s: dict(state="unknown", low_since=None, hs=None, peak=0.0, impulse=0.0, to_cand=None) for s in SIDES}
        self.events: list[dict] = []
        self.steps: list[dict] = []
        self.load = {s: 0.0 for s in SIDES}

    def _filt(self, c: str, x: float) -> float:
        b, a, z = self.b, self.a, self._z[c]
        y = b[0] * x + z[0]
        z[0] = b[1] * x - a[1] * y + z[1]
        z[1] = b[2] * x - a[2] * y
        return y

    def process(self, frame: dict) -> list[dict]:
        """Feed one FSR frame. Returns the steps completed (toe-off confirmed) on this frame."""
        cfg, t, done = self.cfg, frame["Time"], []
        for side in SIDES:
            load = max(0.0, self._filt(f"{side}_forefoot", frame[f"{side}_forefoot"])
                       + self._filt(f"{side}_heel", frame[f"{side}_heel"])) / self.bw
            self.load[side] = load
            s = self._st[side]
            if s["state"] == "unknown":
                if load < cfg.off_bw:
                    s["low_since"] = t if s["low_since"] is None else s["low_since"]
                    if t - s["low_since"] >= cfg.min_swing_s:
                        s["state"] = "swing"
                else:
                    s["low_since"] = None
            elif s["state"] == "swing":
                if load > cfg.on_bw:
                    s.update(state="stance", hs=t, peak=load, impulse=load * self.dt, to_cand=None)
                    self.events.append(dict(Time=t, side=side, event="HS", decided_at=t))
            else:  # stance
                s["peak"] = max(s["peak"], load)
                if load < cfg.off_bw:
                    if s["to_cand"] is None:
                        s["to_cand"] = t
                    if t - s["to_cand"] >= cfg.off_confirm_s:
                        to = s["to_cand"]
                        s["state"] = "swing"
                        if to - s["hs"] >= cfg.min_stance_s:
                            self.events.append(dict(Time=to, side=side, event="TO", decided_at=t))
                            step = dict(side=side, hs_time=s["hs"], to_time=to, decided_at=t, stance_s=to - s["hs"],
                                        peak_bw=s["peak"], impulse_bws=s["impulse"], consumed=False)
                            self.steps.append(step)
                            done.append(step)
                        else:  # too short to be a step: retract its heel strike
                            self.events = [e for e in self.events if not (e["side"] == side and e["Time"] == s["hs"] and e["event"] == "HS")]
                else:
                    s["to_cand"] = None
                    s["impulse"] += load * self.dt
        return done


@dataclasses.dataclass
class BalanceConfig:
    metric: str = "impulse_bws"  # per-step quantity compared left vs right: impulse_bws | stance_s | peak_bw
    ref_si: float = 0.0  # this user's habitual symmetry index (%), from a calibration walk
    threshold: float = 15.0  # cue when |mean SI - ref_si| exceeds this (percentage points)
    window: int = 4  # strides averaged per decision (single strides are too variable, see calibration sd)
    warmup_strides: int = 2  # strides measured before feedback is allowed
    max_pair_gap_s: float = 1.5  # left/right steps further apart than this are not one stride
    evidence_after_cue_s: float = 0.40  # a stride counts as new evidence only if it began this long after the last cue


class BalanceController:
    """Pairs each completed step with the previous unconsumed step of the other foot (one stride),
    and decides on the mean symmetry index of the last `window` strides of fresh evidence."""

    def __init__(self, cfg: BalanceConfig | None = None):
        self.cfg = cfg or BalanceConfig()
        self.strides: list[dict] = []
        self.cues: list[dict] = []
        self._pending = {s: None for s in SIDES}
        self._fresh: list[float] = []  # SIs measured since the last cue (or since warm-up)

    def update(self, step: dict, now: float) -> dict | None:
        cfg = self.cfg
        other = "right" if step["side"] == "left" else "left"
        mate = self._pending[other]
        if mate is None or mate["consumed"] or step["hs_time"] - mate["hs_time"] > cfg.max_pair_gap_s:
            self._pending[step["side"]] = step  # wait for the other foot
            return None
        mate["consumed"] = step["consumed"] = True  # each step is compared exactly once
        self._pending[other] = None
        left, right = (step, mate) if step["side"] == "left" else (mate, step)
        lv, rv = left[cfg.metric], right[cfg.metric]
        si = 100.0 * (lv - rv) / (0.5 * (lv + rv))
        n = len(self.strides)
        stride = dict(index=n, time=now, start=min(left["hs_time"], right["hs_time"]), left=lv, right=rv, si=si,
                      si_mean=float("nan"), deviation=float("nan"), status="ok")
        self.strides.append(stride)
        if n < cfg.warmup_strides:
            stride["status"] = "warmup"
            return None
        if self.cues and stride["start"] < self.cues[-1]["time"] + cfg.evidence_after_cue_s:
            stride["status"] = "stale"  # began before the last cue could have any effect
            return None
        self._fresh.append(si)
        if len(self._fresh) < cfg.window:
            stride["status"] = "collecting"
            return None
        stride["si_mean"] = float(np.mean(self._fresh[-cfg.window:]))
        stride["deviation"] = stride["si_mean"] - cfg.ref_si
        if abs(stride["deviation"]) <= cfg.threshold:
            return None
        over = "left" if stride["deviation"] > 0 else "right"
        under = "right" if over == "left" else "left"
        stride["status"] = "cue"
        cue = dict(time=now, stride=n, si_mean=stride["si_mean"], deviation=stride["deviation"],
                   overloaded_side=over, underloaded_side=under, action=f"SHIFT_WEIGHT_{under.upper()}",
                   last_to_time=max(left["to_time"], right["to_time"]))
        self.cues.append(cue)
        self._fresh = []
        return cue


def calibrate(frames: list[dict], body_weight_n: float, metric: str, det_cfg: DetectorConfig | None = None,
              skip_strides: int = 2) -> dict:
    """Run the detector over a reference walk and return the user's habitual symmetry index and its spread."""
    det = StreamingGaitDetector(body_weight_n, det_cfg)
    bal = BalanceController(BalanceConfig(metric=metric, threshold=float("inf"), warmup_strides=skip_strides, window=1))
    for f in frames:
        for step in det.process(f):
            bal.update(step, f["Time"])
    si = np.array([s["si"] for s in bal.strides[skip_strides:]])
    return dict(metric=metric, ref_si=float(np.mean(si)), sd=float(np.std(si)), n=int(len(si)),
                min=float(si.min()), max=float(si.max()))
