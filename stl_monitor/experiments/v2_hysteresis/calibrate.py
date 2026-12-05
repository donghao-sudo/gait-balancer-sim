"""Calibrate version 2 (hysteresis) for the simulated walker, without touching any test seed.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v2_hysteresis/calibrate.py [--workers 10]

1. Start threshold c_on and baseline from 10 healthy walks (seeds 1, 2, 3, 8, 9, 10, 16, 17, 18, 19;
   version 1 used 3), same rule as version 1: the tightest value at which no 3-stride window of
   healthy walking triggers, plus 25 %. More healthy walks give a less optimistic c_on (fewer false
   vibrations, R2).
2. Stop threshold c_off = kappa * c_on, tuned on weak-calf runs that are not test runs: calf strength
   0.5 and 0.3, seeds 1, 9, 10, bench response (0.10 strength per correct vibration, 0.35 s delay).
   Candidates kappa in {0, 0.1, 0.2, 0.3, 0.4, 0.5}. Rule, fixed before running: take the largest
   kappa for which R4 holds in all 6 tuning runs (a larger c_off ends episodes sooner: fewer
   vibrations); if none, the kappa with the most runs holding R4, ties to the larger kappa.
3. h, the healthy walker's load asymmetry (centre of R4), from the same 10 healthy walks.

Test seeds stay untouched: 0, 4-7 (bench), 11-15 (confirmation), 100-119 (R2).
Writes results/v2_hysteresis/sim/calibration.json and calibration.md.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from gaitmon import requirements as R  # noqa: E402
from gaitmon.hysteresis import HysteresisParams  # noqa: E402
from gaitmon.learn import fit_baseline, fit_thresholds  # noqa: E402
from gaitmon.simrun import run_many  # noqa: E402

OUT = ROOT / "results" / "v2_hysteresis" / "sim"
RUNS = OUT / "runs" / "calibration"
HEALTHY_SEEDS = (1, 2, 3, 8, 9, 10, 16, 17, 18, 19)
TUNE_SEEDS = (1, 9, 10)
TUNE_STRENGTHS = (0.5, 0.3)
KAPPAS = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5)
MAX_CUES = 10
WARMUP_S = 5.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()

    # 1. healthy walks with a monitor that listens but never vibrates
    healthy = [dict(id=f"healthy_seed{s}", out=str(RUNS / "healthy" / f"seed{s}"), policy="listen", strength=1.0, seed=s,
                    seconds=90.0, gain=0.10, delay=0.35) for s in HEALTHY_SEEDS]
    run_many(healthy, workers=a.workers)
    series, asym = [], []
    for s in healthy:
        d = pathlib.Path(s["out"])
        tr = pd.read_csv(d / "monitor_trace.csv")
        series.append(tr[~tr.warmup].a.tolist())
        gt = pd.read_csv(d / "ground_truth_steps.csv").to_dict("records")
        asym += [x for t, x in R.stride_load_asymmetry(gt) if t >= WARMUP_S]
    base = fit_baseline(series)
    th = fit_thresholds(series, base, 3, 0.25, symmetric=True)
    c_on = th["c_left"]
    h = float(np.mean(asym))

    # 2. stop-threshold tuning on non-test weak-calf runs
    tune = []
    for k in KAPPAS:
        p = HysteresisParams(baseline=base, c_left=c_on, c_right=c_on, c_off=k * c_on, max_cues=MAX_CUES).to_dict()
        for st in TUNE_STRENGTHS:
            for seed in TUNE_SEEDS:
                rid = f"tune_k{k:.1f}_s{st:.2f}_seed{seed}"
                tune.append(dict(id=rid, out=str(RUNS / "tune" / rid), policy="hyst", params=p, strength=st, seed=seed,
                                 seconds=90.0, gain=0.10, delay=0.35, healthy=h, kappa=k))
    kap = {s["id"]: s["kappa"] for s in tune}
    df = pd.DataFrame(run_many(tune, workers=a.workers))
    df["kappa"] = [kap[i] for i in df.id]
    rows = []
    for k, g in df.groupby("kappa"):
        rows.append(dict(kappa=k, c_off=k * c_on, r4_held=int((g.rho4 > 0).sum()), runs=len(g), falls=int(g.fell.sum()),
                         vibrations_per_run=float(g.vib_total.mean()), final_strength=float(g.final_strength.mean())))
    tab = pd.DataFrame(rows)
    full = tab[tab.r4_held == tab.runs]
    chosen = float(full.kappa.max()) if len(full) else float(tab.sort_values(["r4_held", "kappa"]).kappa.iloc[-1])
    monitor = HysteresisParams(baseline=base, c_left=c_on, c_right=c_on, c_off=chosen * c_on, max_cues=MAX_CUES)

    v1 = json.loads((ROOT / "results" / "v1_single_threshold" / "sim" / "calibration.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "calibration_tuning_runs.csv", index=False)
    cal = dict(monitor=monitor.to_dict(), kappa=chosen, c_on=c_on, thresholds=th, healthy_seeds=list(HEALTHY_SEEDS),
               healthy_load_asymmetry=h, healthy_load_asymmetry_sd=float(np.std(asym)),
               heel_asymmetry_sd=float(np.std([x for s in series for x in s])), strides=[len(s) for s in series],
               tuning=rows, tune_seeds=list(TUNE_SEEDS), tune_strengths=list(TUNE_STRENGTHS),
               v1_c=v1["monitor"]["c_left"], v1_baseline=v1["monitor"]["baseline"])
    (OUT / "calibration.json").write_text(json.dumps(cal, indent=1, default=float))
    L = ["# Version 2 (hysteresis): simulator calibration", "",
         "Start threshold and baseline from 10 healthy walks (version 1 used 3); stop threshold tuned on weak-calf runs",
         "that are not test runs (calf strength 0.5 and 0.3, seeds 1, 9, 10). No test seed was used.", "",
         "| quantity | version 1 | version 2 |", "|---|---|---|",
         f"| baseline (heel-down asymmetry) | {v1['monitor']['baseline']:+.1f} | {base:+.1f} |",
         f"| start threshold c_on (tightest {max(th['tight_left'], th['tight_right']):.1f} + 25 %) | {v1['monitor']['c_left']:.1f} | {c_on:.1f} |",
         f"| stop threshold c_off | (same as start) | {chosen * c_on:.1f} (kappa = {chosen:.1f}) |",
         f"| vibrations per episode at most | - | {MAX_CUES} |",
         f"| healthy load asymmetry h (centre of R4) | {v1['healthy_load_asymmetry']:+.1f} | {h:+.1f} |", "",
         "Stop-threshold tuning (6 runs per candidate; rule fixed in advance: the largest kappa with R4 held in all runs):", "",
         "| kappa | c_off (points) | R4 held | falls | vibrations per run | final calf strength |", "|---|---|---|---|---|---|"]
    for r in rows:
        mark = " **chosen**" if np.isclose(r["kappa"], chosen) else ""
        L.append(f"| {r['kappa']:.1f}{mark} | {r['c_off']:.1f} | {r['r4_held']}/{r['runs']} | {r['falls']}/{r['runs']} | "
                 f"{r['vibrations_per_run']:.1f} | {r['final_strength']:.2f} |")
    L.append("")
    (OUT / "calibration.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
