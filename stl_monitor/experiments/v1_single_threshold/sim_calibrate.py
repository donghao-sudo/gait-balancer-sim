"""Calibrate the monitor for the simulated walker (a different "wearer" from the insole participant).

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v1_single_threshold/sim_calibrate.py

Healthy walks (calf strength 1.0) on the calibration seeds 1, 9 and 10 (never the test seeds 0, 4-7),
90 s each, with a monitor that listens but never cues. From them:
  * baseline and threshold c, learned exactly as on the insole data (tightest c at which no 3-stride
    window of balanced walking triggers, one threshold for both feet, +25 %);
  * h, the healthy walker's ground-truth load asymmetry, the centre of requirement R4's band;
  * how well the simulator step detector finds the ground-truth landings and foot lifts.
Writes results/v1_single_threshold/sim/calibration.json and results/v1_single_threshold/sim/calibration.md.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from gaitmon import requirements as R  # noqa: E402
from gaitmon.learn import fit_baseline, fit_thresholds  # noqa: E402
from gaitmon.monitor import MonitorParams  # noqa: E402
from gaitmon.simrun import run_many  # noqa: E402

OUT = ROOT / "results" / "v1_single_threshold" / "sim"
RUNS = OUT / "runs" / "calibration"
SEEDS = (1, 9, 10)
SECONDS = 90.0
WARMUP_S = 5.0  # gait initiation, excluded from h


def match(truth, det, tol=0.05):
    used, pairs = np.zeros(len(det), bool), []
    for i, t in enumerate(truth):
        if len(det) == 0:
            break
        d = np.abs(det - t)
        d[used] = np.inf
        j = int(np.argmin(d))
        if d[j] <= tol:
            used[j] = True
            pairs.append((i, j))
    return pairs, int((~used).sum()), len(truth) - len(pairs)


def main():
    specs = [dict(id=f"healthy_seed{s}", out=str(RUNS / f"seed{s}"), policy="listen", strength=1.0, seed=s,
                  seconds=SECONDS, gain=0.10, delay=0.35) for s in SEEDS]
    res = run_many(specs, workers=len(specs))
    series, asym, det = [], [], dict(landing=[], foot_lift=[], heel_lift=[], found=dict(HS=0, TO=0), missed=dict(HS=0, TO=0),
                                     extra=dict(HS=0, TO=0))
    for s in specs:
        d = pathlib.Path(s["out"])
        tr = pd.read_csv(d / "monitor_trace.csv")
        series.append(tr[~tr.warmup].a.tolist())
        gt = pd.read_csv(d / "ground_truth_steps.csv").to_dict("records")
        asym += [a for t, a in R.stride_load_asymmetry(gt) if t >= WARMUP_S]
        ev, st = pd.read_csv(d / "ground_truth.csv"), pd.read_csv(d / "detected_steps.csv")
        for side in ("left", "right"):
            e, x = ev[ev.side == side], st[st.side == side]
            for kind, col, key in (("HS", "t_land", "landing"), ("TO", "t_foot_lift", "foot_lift")):
                tt = e[e.event == kind].Time.to_numpy()
                dd = x[col].dropna().to_numpy()
                pairs, a, b = match(tt, dd)
                det["found"][kind] += len(pairs); det["extra"][kind] += a; det["missed"][kind] += b
                det[key] += [dd[j] - tt[i] for i, j in pairs]
    base = fit_baseline(series)
    th = fit_thresholds(series, base, 3, 0.25, symmetric=True)
    monitor = MonitorParams(baseline=base, c_left=th["c_left"], c_right=th["c_right"])
    hw = json.loads((ROOT / "results" / "v1_single_threshold" / "hardware" / "thresholds_all.json").read_text())
    transfer = MonitorParams(baseline=base, c_left=hw["c_left"], c_right=hw["c_right"])
    h = float(np.mean(asym))
    cal = dict(seeds=list(SEEDS), seconds=SECONDS, monitor=monitor.to_dict(), hardware_transfer=transfer.to_dict(),
               thresholds=th, healthy_load_asymmetry=h, healthy_load_asymmetry_sd=float(np.std(asym)),
               strides=[len(s) for s in series], heel_asymmetry_sd=float(np.std([x for s in series for x in s])),
               step_detection=dict(
                   landing=dict(found=det["found"]["HS"], missed=det["missed"]["HS"], extra=det["extra"]["HS"],
                                error_ms_mean=1000 * float(np.mean(det["landing"])), error_ms_sd=1000 * float(np.std(det["landing"]))),
                   foot_lift=dict(found=det["found"]["TO"], missed=det["missed"]["TO"], extra=det["extra"]["TO"],
                                  error_ms_mean=1000 * float(np.mean(det["foot_lift"])), error_ms_sd=1000 * float(np.std(det["foot_lift"])))),
               runs=res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "calibration.json").write_text(json.dumps(cal, indent=1, default=float))
    sd = cal["step_detection"]
    L = ["# Simulator calibration (healthy walker, seeds 1, 9, 10, 90 s each)", "",
         "| quantity | value |", "|---|---|",
         f"| heel-down asymmetry baseline | {base:+.1f} points (per-stride sd {cal['heel_asymmetry_sd']:.1f}) |",
         f"| threshold c (tightest {max(th['tight_left'], th['tight_right']):.1f}, +25 %) | {th['c_left']:.1f} points |",
         f"| hardware threshold (transfer check) | {hw['c_left']:.1f} points |",
         f"| healthy load asymmetry h (centre of R4) | {h:+.1f} points (per-stride sd {cal['healthy_load_asymmetry_sd']:.1f}) |",
         f"| strides per run after warm-up | {', '.join(map(str, cal['strides']))} |", "",
         "Simulator step detector vs ground truth (matched within +-50 ms):", "",
         "| event | found | missed | extra | error mean +- sd (ms) |", "|---|---|---|---|---|",
         f"| landing | {sd['landing']['found']} | {sd['landing']['missed']} | {sd['landing']['extra']} | "
         f"{sd['landing']['error_ms_mean']:+.1f} +- {sd['landing']['error_ms_sd']:.1f} |",
         f"| foot lift | {sd['foot_lift']['found']} | {sd['foot_lift']['missed']} | {sd['foot_lift']['extra']} | "
         f"{sd['foot_lift']['error_ms_mean']:+.1f} +- {sd['foot_lift']['error_ms_sd']:.1f} |", ""]
    (OUT / "calibration.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
