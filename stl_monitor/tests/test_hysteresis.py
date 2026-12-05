"""Unit tests for version 2 of the monitor (hysteresis). No simulator needed.

    third_party/Kinesis/.venv/bin/python -m pytest stl_monitor/tests -q
"""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from gaitmon.hysteresis import HysteresisMonitor, HysteresisParams  # noqa: E402
from gaitmon.monitor import GaitMonitor, MonitorParams  # noqa: E402
from gaitmon.sim_bridge import HysteresisPolicy  # noqa: E402
from test_gaitmon import feed, sim_frames  # noqa: E402

BIG = (1.0, 0.7)       # left heel 35 points longer: beyond c_on = 10
MID = (0.94, 0.86)     # about 9 points: inside c_on, still above c_off = 3
EVEN = (0.8, 0.8)      # 0 points: below c_off


def params(**kw):
    p = dict(baseline=0.0, c_left=10.0, c_right=10.0, c_off=3.0, window=3, off_window=2, gap=4, warmup=0, max_cues=10)
    p.update(kw)
    return HysteresisParams(**p)


def vib_strides(v):
    return [i for i, x in enumerate(v) if x]


def test_balanced_walk_never_vibrates():
    assert set(feed(HysteresisMonitor(params()), [EVEN] * 30)) == {None}


def test_keeps_vibrating_while_inside_c_on_but_above_c_off():
    """Version 1 stops once strides fall inside c; version 2 keeps going until they fall below c_off."""
    seq = [BIG] * 3 + [MID] * 12
    v1 = feed(GaitMonitor(MonitorParams(baseline=0.0, c_left=10.0, c_right=10.0, warmup=0)), seq)
    v2 = feed(HysteresisMonitor(params()), seq)
    assert vib_strides(v1) == [2]
    assert vib_strides(v2) == [2, 7, 12] and set(x for x in v2 if x) == {"left"}


def test_stops_after_two_strides_below_c_off():
    mon = HysteresisMonitor(params())
    v = feed(mon, [BIG] * 3 + [MID] * 3 + [EVEN] * 2 + [MID] * 10)
    assert vib_strides(v) == [2]                      # episode ended at the 2nd even stride, before the wait ran out
    assert mon.trace[7]["active"] == "" and mon.active is None
    # a single stride below c_off does not end it
    mon = HysteresisMonitor(params())
    v = feed(mon, [BIG] * 3 + [MID] * 2 + [EVEN] + [MID] * 5)
    assert vib_strides(v) == [2, 7]


def test_cap_limits_vibrations_per_episode():
    mon = HysteresisMonitor(params(max_cues=3))
    v = feed(mon, [BIG] * 40)
    assert len(vib_strides(v)) == 3 and mon.trace[-1]["capped"] is True


def test_opposite_overload_starts_a_new_episode():
    mon = HysteresisMonitor(params())
    v = feed(mon, [BIG] * 3 + [(0.7, 1.0)] * 9)
    assert [v[i] for i in vib_strides(v)] == ["left", "right"]
    assert {r["episode"] for r in mon.trace if r["active"]} == {1, 2}


def test_hysteresis_policy_vibrates_overloaded_foot_and_flips_cue():
    steps = []
    for i in range(14):
        t0 = 0.5 + 1.2 * i
        steps += [("left", t0, 0.45, 0.5), ("right", t0 + 0.6, 0.75, 0.8)]
    pol = HysteresisPolicy(params(warmup=2))
    pol.reset({})
    cues = [c for c in (pol.step(fr) for fr in sim_frames(steps, 18.0)) if c]
    assert cues and set(cues) == {"left"}
    assert {x["foot"] for x in pol.vibrations} == {"right"}
