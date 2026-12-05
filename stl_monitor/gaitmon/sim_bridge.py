"""Connects the STL monitor to the simulator test bench (test_policy.py).

STAND-IN for the simulator connection owned by the original developer: a minimal version written
against the agreed interface so the closed-loop runs and falsification could be done before it
arrives. The developer's version can replace this file without other changes as long as it calls

    GaitMonitor.on_step(side, t_land, t_heel_lift, t_foot_lift)      (seconds)

for every detected step and turns the returned foot into the bench's cue. Both versions of the
monitor have this interface: GaitMonitor (version 1, single threshold, STLPolicy) and
HysteresisMonitor (version 2, separate start and stop thresholds, HysteresisPolicy).

Cue translation: the monitor names the OVERLOADED foot (vibrate it: "move weight off this foot");
the bench's cue names the leg that should take MORE load. So vibrating the right foot is the
bench cue "left", and vice versa.

    PY=third_party/Kinesis/.venv/bin/python
    MUJOCO_GL=cgl $PY test_policy.py --policy stl_monitor/gaitmon/sim_bridge.py:STLPolicy

Parameters come from results/v1_single_threshold/sim/calibration.json (written by experiments/v1_single_threshold/sim_calibrate.py):
STLPolicy uses the simulator walker's own baseline and thresholds; STLPolicyHardwareC keeps the
walker's baseline but uses the threshold learned on the insole recordings (transfer check).
"""

from __future__ import annotations

import json
import pathlib
import sys
from typing import Optional

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # the bench loads this file by path after changing directory
    sys.path.insert(0, str(ROOT))

from gaitmon.hysteresis import HysteresisMonitor, HysteresisParams  # noqa: E402
from gaitmon.monitor import GaitMonitor, MonitorParams  # noqa: E402
from gaitmon.steps import SimParams, SimStepDetector  # noqa: E402

CALIBRATION = ROOT / "results" / "v1_single_threshold" / "sim" / "calibration.json"
CALIBRATION_V2 = ROOT / "results" / "v2_hysteresis" / "sim" / "calibration.json"
OTHER = {"left": "right", "right": "left"}


def load_params(key: str = "monitor", path=CALIBRATION, params_cls=MonitorParams):
    return params_cls.from_dict(json.loads(pathlib.Path(path).read_text())[key])


class STLPolicy:
    """Bench policy (version 1): simulator insole frames -> steps -> STL monitor -> bench cue."""

    calibration, calibration_key = CALIBRATION, "monitor"
    monitor_cls, params_cls = GaitMonitor, MonitorParams

    def __init__(self, params=None, det_params: Optional[SimParams] = None):
        self.params = params if params is not None else load_params(self.calibration_key, self.calibration, self.params_cls)
        self.det_params = det_params
        self.reset({})

    def reset(self, info: dict):
        self.detector = SimStepDetector(self.det_params)
        self.monitor = self.monitor_cls(self.params)
        self.steps, self.vibrations = [], []

    def step(self, frame: dict):
        cue = None
        for s in self.detector.update(frame):
            self.steps.append(s)
            foot = self.monitor.on_step(s.side, s.t_land, s.t_heel_lift, s.t_foot_lift, t_now=frame["Time"])
            if foot is not None:
                self.vibrations.append(dict(t=frame["Time"], foot=foot, level=self.monitor.last_level))
                cue = OTHER[foot]
        return cue


class STLPolicyHardwareC(STLPolicy):
    """Same monitor with the threshold learned on the insole recordings (and the walker's own baseline)."""

    calibration_key = "hardware_transfer"


class HysteresisPolicy(STLPolicy):
    """Version 2: the hysteresis monitor (separate start and stop thresholds), with its own calibration
    (results/v2_hysteresis/sim/calibration.json, written by experiments/v2_hysteresis/calibrate.py).

        MUJOCO_GL=cgl $PY test_policy.py --policy stl_monitor/gaitmon/sim_bridge.py:HysteresisPolicy
    """

    calibration, calibration_key = CALIBRATION_V2, "monitor"
    monitor_cls, params_cls = HysteresisMonitor, HysteresisParams


class ListeningPolicy(STLPolicy):
    """Records steps and strides but never cues (calibration runs)."""

    def __init__(self, det_params: Optional[SimParams] = None):
        super().__init__(MonitorParams(baseline=0.0, c_left=float("inf"), c_right=float("inf")), det_params)
