"""Unit tests for the STL gait monitor (no simulator needed).

    third_party/Kinesis/.venv/bin/python -m pytest stl_monitor/tests -q
"""

from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gaitmon import requirements as R  # noqa: E402
from gaitmon.hardware import DATA, read_trial, replay  # noqa: E402
from gaitmon.learn import fit_thresholds, tightest_thresholds  # noqa: E402
from gaitmon.monitor import GaitMonitor, MonitorParams, asymmetry, strength_level  # noqa: E402
from gaitmon.sim_bridge import STLPolicy  # noqa: E402
from gaitmon.steps import HwStepDetector, SimStepDetector, Step  # noqa: E402


def feed(mon, heel_pairs, stride_s=1.2):
    """Feed strides with the given (left, right) heel-down times; returns the vibrations per stride."""
    out = []
    for i, (hl, hr) in enumerate(heel_pairs):
        t0 = i * stride_s
        mon.add_step(Step("left", t0, t0 + hl, t0 + hl + 0.05, t0 + hl + 0.1))
        out.append(mon.add_step(Step("right", t0 + 0.6, t0 + 0.6 + hr, t0 + 0.65 + hr, t0 + 0.7 + hr)))
    return out


def test_asymmetry_sign():
    assert asymmetry(1.1, 0.9) == pytest.approx(20.0)
    assert asymmetry(0.9, 1.1) < 0


def test_balanced_walk_never_vibrates():
    mon = GaitMonitor(MonitorParams(baseline=0.0, c_left=10.0, c_right=10.0))
    assert set(feed(mon, [(0.8, 0.8)] * 20)) == {None}


def test_overloaded_left_vibrates_left_after_window_and_waits():
    mon = GaitMonitor(MonitorParams(baseline=0.0, c_left=10.0, c_right=10.0, window=3, gap=4, warmup=2))
    v = feed(mon, [(0.8, 0.8)] * 2 + [(1.0, 0.7)] * 16)  # 2 warm-up strides, then left 35 points longer
    vib_idx = [i for i, x in enumerate(v) if x]
    assert all(v[i] == "left" for i in vib_idx)
    assert vib_idx[0] == 2 + 2          # third full stride after warm-up completes the window
    assert all(b - a == 5 for a, b in zip(vib_idx, vib_idx[1:]))  # then every gap + 1 strides
    rows = [r for r in mon.trace if r["rho_l"] is not None]
    assert rows[0]["rho_l"] == pytest.approx(asymmetry(1.0, 0.7) - 10.0)


def test_one_normal_stride_breaks_the_window():
    mon = GaitMonitor(MonitorParams(baseline=0.0, c_left=10.0, c_right=10.0, warmup=0))
    v = feed(mon, [(1.0, 0.7), (1.0, 0.7), (0.8, 0.8), (1.0, 0.7), (1.0, 0.7)])
    assert set(v) == {None}


def test_strength_levels():
    assert [strength_level(r, 10.0) for r in (1, 5, 6, 10, 11)] == [1, 1, 2, 2, 3]


def test_missing_heel_lift_skips_stride():
    mon = GaitMonitor(MonitorParams(baseline=0.0, c_left=10.0, c_right=10.0, warmup=0))
    mon.add_step(Step("left", 0.0, None, 0.8, 0.9))
    mon.add_step(Step("right", 0.6, 1.3, 1.4, 1.5))
    assert mon.n_valid == 0 and mon.trace == []


def test_tightest_thresholds_and_margin():
    series = [[0, 5, 6, 7, 1, -4, -5, -6, 0]]
    tl, tr, n = tightest_thresholds(series, 0.0, 3)
    assert (tl, tr, n) == (5, 4, 7)
    th = fit_thresholds(series, 0.0, 3, 0.25, symmetric=True)
    assert th["c_left"] == th["c_right"] == pytest.approx(6.25)
    th2 = fit_thresholds(series, 0.0, 3, 0.25, symmetric=False)
    assert (th2["c_left"], th2["c_right"]) == (pytest.approx(6.25), pytest.approx(5.0))


def synth_hw(steps, t_end, dt=0.02, swing_heel=200.0, swing_fore=400.0):
    """steps: (side, t_land, heel_down_s, stance_s). Heel saturates while down; forefoot loads 0.1 s in."""
    rows, t = [], 0.0
    while t < t_end:
        vals = {}
        for side in ("left", "right"):
            h, f = swing_heel, swing_fore
            for s, t0, hd, st in steps:
                if s == side and t0 <= t < t0 + st:
                    h = 4095.0 if t < t0 + hd else 900.0
                    f = 2200.0 if t >= t0 + 0.1 else swing_fore
            vals[side] = (h, f)
        rows.append((round(t, 4), vals["left"][0], vals["left"][1], vals["right"][0], vals["right"][1]))
        t += dt
    return rows


def test_hw_detector_times_and_dropout():
    rows = synth_hw([("left", 1.0, 0.70, 0.75), ("right", 1.6, 0.70, 0.75), ("left", 2.2, 0.70, 0.75)], 3.5)
    rows = [(t, 0.0 if 1.3 <= t < 1.36 else lh, lf, rh, rf) for t, lh, lf, rh, rf in rows]  # loose wire mid-stance
    det, steps = HwStepDetector(), []
    for r in rows:
        steps += det.update(*r)
    left = [s for s in steps if s.side == "left"]
    assert len(left) == 2 and len([s for s in steps if s.side == "right"]) == 1
    s = left[0]
    assert s.t_land == pytest.approx(1.0, abs=0.025)
    assert s.heel_s == pytest.approx(0.70, abs=0.03)       # the dropout did not end the heel contact
    assert s.stance_s == pytest.approx(0.75, abs=0.03)


def test_hw_detector_ignores_short_heel_bounce():
    rows = synth_hw([("left", 1.0, 0.04, 0.06), ("left", 1.12, 0.70, 0.75)], 2.5)
    det, steps = HwStepDetector(), []
    for r in rows:
        steps += det.update(*r)
    assert len(steps) == 1 and steps[0].t_land == pytest.approx(1.12, abs=0.025)


def sim_frames(steps, t_end, dt=0.01, bounce=False):
    frames, t = [], dt
    while t <= t_end + 1e-9:
        fr = {"Time": round(t, 4)}
        for side in ("left", "right"):
            heel = fore = 0.0
            for s, t0, hd, st in steps:
                if s == side and t0 <= t < t0 + st:
                    heel = 400.0 if t < t0 + hd else 0.0
                    fore = 300.0 if t >= t0 + 0.1 else 0.0
                    if bounce and t0 + 0.05 <= t < t0 + 0.08:
                        heel = 0.0
            fr[f"{side}_heel"], fr[f"{side}_forefoot"] = heel, fore
        frames.append(fr)
        t += dt
    return frames


def test_sim_detector_heel_bounce_does_not_end_heel_contact():
    det, steps = SimStepDetector(), []
    for fr in sim_frames([("left", 0.5, 0.5, 0.7)], 2.0, bounce=True):
        steps += det.update(fr)
    assert len(steps) == 1
    assert steps[0].heel_s == pytest.approx(0.5, abs=0.02)
    assert steps[0].stance_s == pytest.approx(0.7, abs=0.02)


def test_sim_bridge_vibrates_overloaded_foot_and_flips_cue():
    """Right heel stays down much longer -> the right foot is overloaded -> vibrate right = bench cue 'left'."""
    steps = []
    for i in range(12):
        t0 = 0.5 + 1.2 * i
        steps += [("left", t0, 0.45, 0.5), ("right", t0 + 0.6, 0.75, 0.8)]
    pol = STLPolicy(MonitorParams(baseline=0.0, c_left=10.0, c_right=10.0))
    pol.reset({})
    cues = [c for c in (pol.step(fr) for fr in sim_frames(steps, 16.0)) if c]
    assert cues and set(cues) == {"left"}
    assert {v["foot"] for v in pol.vibrations} == {"right"}


def test_r4_pairs_strides_and_counts_falls():
    gt = []
    for i in range(40):
        t = 2.0 * i
        gt += [dict(side="left", to_time=t + 0.8, impulse_ns=100.0), dict(side="right", to_time=t + 1.4, impulse_ns=100.0)]
    pairs = R.stride_load_asymmetry(gt)
    assert len(pairs) == 40 and all(a == 0.0 for _, a in pairs)
    assert R.r4(gt, healthy=-4.0, fell=False)["rho"] == pytest.approx(6.0)
    assert R.r4(gt, healthy=-4.0, fell=True)["rho"] == -10.0


@pytest.mark.skipif(not (DATA / "real" / "left_longer_1.csv").exists(), reason="insole data not present")
def test_replay_left_longer_vibrates_left_only():
    res = replay(read_trial(DATA / "real" / "left_longer_1.csv"), MonitorParams(baseline=-3.0, c_left=17.7, c_right=17.7))
    feet = {v["foot"] for v in res["vibrations"]}
    assert feet == {"left"}
