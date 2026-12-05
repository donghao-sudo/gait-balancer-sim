"""The insole recordings in data/gait_data_1/ and their sample-by-sample replay through the monitor.

Each trial CSV is `time_ms,LH,LF,RH,RF`: 50 Hz raw ESP32 ADC counts (0-4095) of the left / right
heel and forefoot sensors. Replay feeds the rows one at a time, in order, exactly as a live insole
would, and logs when and where the monitor would vibrate.
"""

from __future__ import annotations

import csv
import pathlib
import re
from typing import List, Optional

from .monitor import GaitMonitor, MonitorParams
from .steps import HwParams, HwStepDetector, Step

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "gait_data_1"

CONDITIONS = ["normal", "fast", "slow", "left_longer", "right_longer", "left_heavy", "right_heavy"]
# The foot that should vibrate (the overloaded foot); None = balanced walking, no vibration expected.
EXPECTED = {"normal": None, "fast": None, "slow": None, "left_longer": "left", "right_longer": "right",
            "left_heavy": "left", "right_heavy": "right"}
# "balanced" and "longer" make the main result; the heavy conditions are scored separately ("hard").
CATEGORY = {"normal": "balanced", "fast": "balanced", "slow": "balanced", "left_longer": "longer",
            "right_longer": "longer", "left_heavy": "heavy", "right_heavy": "heavy"}
BALANCED = [c for c in CONDITIONS if EXPECTED[c] is None]


def read_trial(path) -> List[tuple]:
    """Rows of (t_s, LH, LF, RH, RF)."""
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        return [(int(x["time_ms"]) / 1000.0, float(x["LH"]), float(x["LF"]), float(x["RH"]), float(x["RF"])) for x in r]


def real_trials(root=DATA) -> List[dict]:
    out = []
    for p in sorted((pathlib.Path(root) / "real").glob("*_[0-9].csv")):
        m = re.match(r"(.+)_(\d)$", p.stem)
        out.append(dict(name=p.stem, condition=m.group(1), trial=int(m.group(2)), path=p))
    return out


def generated_trials(root=DATA) -> List[dict]:
    root = pathlib.Path(root) / "generated"
    out = []
    for p in sorted((root / "data").glob("*.csv")):
        m = re.match(r"(.+)_(\d+)$", p.stem)
        out.append(dict(name=p.stem, condition=m.group(1), trial=int(m.group(2)), path=p,
                        events=root / "labels" / f"{p.stem}_events.csv", artifacts=root / "labels" / f"{p.stem}_artifacts.csv"))
    return out


def detect_steps(rows, params: Optional[HwParams] = None, flush: bool = False) -> List[Step]:
    """All steps of a recording; flush=True adds the step still in progress at the end (for scoring)."""
    det, steps = HwStepDetector(params), []
    for row in rows:
        steps.extend(det.update(*row))
    return steps + (det.flush() if flush else [])


def listening_params(window: int = 3, warmup: int = 2) -> MonitorParams:
    """A monitor that records strides but never vibrates (used to learn baseline and thresholds)."""
    return MonitorParams(baseline=0.0, c_left=float("inf"), c_right=float("inf"), window=window, warmup=warmup)


def replay(rows, params, det_params: Optional[HwParams] = None, monitor_cls=GaitMonitor) -> dict:
    """Run detector + monitor live over one recording. Returns steps, the per-stride trace and vibrations.
    `monitor_cls` is the monitor version (default: version 1, GaitMonitor; version 2: HysteresisMonitor)."""
    det, mon = HwStepDetector(det_params), monitor_cls(params)
    steps, vibs = [], []
    for row in rows:
        for s in det.update(*row):
            steps.append(s)
            foot = mon.on_step(s.side, s.t_land, s.t_heel_lift, s.t_foot_lift, t_now=row[0])
            if foot is not None:
                vibs.append(dict(t=row[0], foot=foot, level=mon.last_level, stride=mon.n_valid))
    return dict(steps=steps, trace=mon.trace, vibrations=vibs)
