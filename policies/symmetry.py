"""Load-symmetry feedback policy.

    third_party/Kinesis/.venv/bin/python test_policy.py --policy policies/symmetry.py:SymmetryPolicy

1. Step detection (per foot, causal): heel + forefoot, low-pass filtered, as a fraction of body
   weight. Heel strike when the load rises above ON_BW after the foot was seen unloaded; toe-off
   when it stays below OFF_BW for OFF_CONFIRM_S. The load impulse of the stance is the step's size.
   (Adapted from the earlier gaitsim/controller.py detector, which scored F1 0.999 on heel strikes
   and 0.98 on toe-offs against ground truth.)
2. Symmetry at every step: each completed step is paired with the most recent step of the other
   foot, SI = 100 (L - R) / mean(L, R). Consecutive pairs share a step, so a new comparison comes
   with every step (~0.55 s) instead of every stride.
3. Decision, on the deviation of SI from this walker's healthy SI (REF_SI; it is not symmetric).
   Detection (no weak side known yet):
   - big:  one pair deviates by more than BIG_DEV, in the same direction as the pair before it;
   - fast: the last FAST_N pairs all deviate by more than FAST_DEV in the same direction;
   - slow: the mean of the last SLOW_N pairs deviates by more than SLOW_DEV.
   Recovery (after a big or fast cue has shown which leg is weak), for further cues on that leg:
   - one pair deviates by more than REC_BIG_DEV, or the mean of the last REC_N pairs by more than
     REC_DEV. A weakness already seen makes a smaller deviation on the same side credible; this
     never applies on a walker that has not shown a large asymmetry, so it adds no false alarms
     there. A deviation toward the other leg still needs the detection rules.
   The cue names the under-loaded leg. After a cue, a pair counts as evidence only if its newer
   step began after the wearer reacted (cue + REACTION_S), so the effect of a cue is measured
   before the next one. Severe weakness can make the walker fall within ~10 s, so large
   deviations are acted on at once instead of waiting for an average.
"""

from __future__ import annotations

import math

SIDES = ("left", "right")

# Healthy symmetry of this walker: mean and single-stride sd of SI on calibration seeds 1, 9, 10
# (not among the evaluation seeds); see outputs_kinesis/calibration.json.
REF_SI = -4.9
REF_SD = 5.5

# step detection
CUTOFF_HZ = 12.0
ON_BW = 0.05
OFF_BW = 0.03
OFF_CONFIRM_S = 0.08
MIN_SWING_S = 0.10
MIN_STANCE_S = 0.15
MAX_PAIR_GAP_S = 1.5

# decision (thresholds in SI points of deviation from REF_SI; healthy recordings, pair by pair:
# single |dev| <= 23, runs of 3 same-sign <= 11.4, 12-pair mean <= 6.4, 8-pair mean >= -6.7)
IGNORE_BEFORE_S = 1.5   # steps starting earlier are the start-up transient, not gait
BIG_DEV = 40.0
FAST_N, FAST_DEV = 3, 22.0
SLOW_N, SLOW_DEV = 12, 10.0
REC_BIG_DEV = 25.0
REC_N, REC_DEV = 8, 8.0
REACTION_S = 0.35       # the wearer's assumed reaction delay


class _LowPass:
    """Causal 2nd-order Butterworth low-pass (bilinear transform), direct form II transposed."""

    def __init__(self, cutoff_hz: float, fs: float):
        k = math.tan(math.pi * cutoff_hz / fs)
        n = 1.0 / (1.0 + math.sqrt(2.0) * k + k * k)
        self.b0 = k * k * n
        self.b1 = 2.0 * self.b0
        self.b2 = self.b0
        self.a1 = 2.0 * (k * k - 1.0) * n
        self.a2 = (1.0 - math.sqrt(2.0) * k + k * k) * n
        self.z1 = self.z2 = 0.0

    def __call__(self, x: float) -> float:
        y = self.b0 * x + self.z1
        self.z1 = self.b1 * x - self.a1 * y + self.z2
        self.z2 = self.b2 * x - self.a2 * y
        return y


class SymmetryPolicy:
    def reset(self, info):
        self.bw = info["body_weight_n"]
        self.dt = info["dt"]
        fs = 1.0 / self.dt
        self.filt = {c: _LowPass(CUTOFF_HZ, fs) for s in SIDES for c in (f"{s}_forefoot", f"{s}_heel")}
        self.foot = {s: dict(state="unknown", low_since=None, hs=None, impulse=0.0, to_cand=None) for s in SIDES}
        self.last_step = {s: None for s in SIDES}  # most recent completed step per foot
        self.fresh = []        # deviations of pairs that count as evidence since the last cue
        self.weak_side = None  # set by a big or fast cue; enables the recovery rules
        self.last_cue = -1e9
        # kept for inspection / offline evaluation
        self.steps, self.strides, self.cues = [], [], []

    # ---------------------------------------------------------------- step detection
    def _foot_update(self, side: str, t: float, frame: dict):
        load = (self.filt[f"{side}_forefoot"](frame[f"{side}_forefoot"])
                + self.filt[f"{side}_heel"](frame[f"{side}_heel"]))
        load = max(0.0, load) / self.bw
        s = self.foot[side]
        if s["state"] == "unknown":  # wait until the foot has been seen unloaded
            if load < OFF_BW:
                if s["low_since"] is None:
                    s["low_since"] = t
                if t - s["low_since"] >= MIN_SWING_S:
                    s["state"] = "swing"
            else:
                s["low_since"] = None
        elif s["state"] == "swing":
            if load > ON_BW:
                s.update(state="stance", hs=t, impulse=load * self.dt, to_cand=None)
        else:  # stance
            if load < OFF_BW:
                if s["to_cand"] is None:
                    s["to_cand"] = t
                if t - s["to_cand"] >= OFF_CONFIRM_S:
                    s["state"] = "swing"
                    if s["to_cand"] - s["hs"] >= MIN_STANCE_S:
                        return dict(side=side, hs_time=s["hs"], to_time=s["to_cand"], impulse=s["impulse"])
            else:
                s["to_cand"] = None
                s["impulse"] += load * self.dt
        return None

    # ---------------------------------------------------------------- pair symmetry
    def _pair(self, step: dict, t: float):
        other = "right" if step["side"] == "left" else "left"
        mate = self.last_step[other]
        self.last_step[step["side"]] = step
        if mate is None or step["hs_time"] - mate["hs_time"] > MAX_PAIR_GAP_S:
            return None
        left, right = (step, mate) if step["side"] == "left" else (mate, step)
        lv, rv = left["impulse"], right["impulse"]
        si = 100.0 * (lv - rv) / (0.5 * (lv + rv))
        pair = dict(time=t, first=min(left["hs_time"], right["hs_time"]), newer=step["hs_time"],
                    si=si, deviation=si - REF_SI)
        self.strides.append(pair)
        return pair

    # ---------------------------------------------------------------- decision
    def _decide(self, pair: dict, t: float):
        if pair["first"] < IGNORE_BEFORE_S:
            return None
        if pair["newer"] < self.last_cue + REACTION_S:
            return None  # its newer step began before the wearer could have reacted to the last cue
        prev = self.fresh[-1] if self.fresh else None
        self.fresh.append(pair["deviation"])
        d = pair["deviation"]
        dev = rule = None
        recent = self.fresh[-FAST_N:]
        if abs(d) > BIG_DEV and (prev is None or (prev > 0) == (d > 0)):  # a lone stumble cannot flip the side
            dev, rule = d, "big"
        elif len(recent) == FAST_N and (all(x > FAST_DEV for x in recent) or all(x < -FAST_DEV for x in recent)):
            dev, rule = sum(recent) / FAST_N, "fast"
        elif len(self.fresh) >= SLOW_N and abs(sum(self.fresh[-SLOW_N:]) / SLOW_N) > SLOW_DEV:
            dev, rule = sum(self.fresh[-SLOW_N:]) / SLOW_N, "slow"
        elif self.weak_side is not None:
            sign = -1.0 if self.weak_side == "left" else 1.0  # left weak: deviation is negative
            mean = sum(self.fresh[-REC_N:]) / REC_N if len(self.fresh) >= REC_N else 0.0
            if sign * d > REC_BIG_DEV:
                dev, rule = d, "rec_big"
            elif sign * mean > REC_DEV:
                dev, rule = mean, "rec_mean"
        if dev is None:
            return None
        cue = "left" if dev < 0 else "right"  # SI below normal: left carries less, so it should take more
        if rule in ("big", "fast"):
            self.weak_side = cue
        self.cues.append(dict(time=t, side=cue, deviation=dev, rule=rule))
        self.last_cue = t
        self.fresh = []
        return cue

    def step(self, frame):
        t = frame["Time"]
        cue = None
        for side in SIDES:
            step = self._foot_update(side, t, frame)
            if step is None:
                continue
            self.steps.append(step)
            pair = self._pair(step, t)
            if pair is not None:
                cue = self._decide(pair, t) or cue
        return cue
