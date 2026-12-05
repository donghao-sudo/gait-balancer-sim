"""Version 2 (hysteresis) on the test bench's standard levels, compared with version 1 on the same runs.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v2_hysteresis/bench.py [--workers 10]

Left calf strength 1.0, 0.5, 0.4, 0.3, 0.25; test seeds 0, 4, 5, 6, 7; 90 s; bench wearer response
(gain 0.10, delay 0.35 s). The no-feedback and version 1 rows come from
results/v1_single_threshold/sim/bench.csv (same seeds, deterministic simulator).
Writes results/v2_hysteresis/sim/bench.csv and bench.md; raw runs in results/v2_hysteresis/sim/runs/bench/.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from gaitmon.simrun import run_many  # noqa: E402

OUT = ROOT / "results" / "v2_hysteresis" / "sim"
RUNS = OUT / "runs" / "bench"
V1 = ROOT / "results" / "v1_single_threshold" / "sim" / "bench.csv"
STRENGTHS = (1.0, 0.5, 0.4, 0.3, 0.25)
SEEDS = (0, 4, 5, 6, 7)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    cal = json.loads((OUT / "calibration.json").read_text())
    specs = [dict(id=f"hyst_s{st:.2f}_seed{seed}", out=str(RUNS / f"hyst_s{st:.2f}_seed{seed}"), policy="hyst",
                  params=cal["monitor"], strength=st, seed=seed, seconds=90.0, gain=0.10, delay=0.35,
                  healthy=cal["healthy_load_asymmetry"]) for st in STRENGTHS for seed in SEEDS]
    v2 = pd.DataFrame(run_many(specs, workers=a.workers))
    v2.insert(1, "setup", "v2_hysteresis")
    v1 = pd.read_csv(V1)
    v1 = v1[v1.setup.isin(["none", "stl"])].copy()
    v1["setup"] = v1.setup.map({"none": "none", "stl": "v1_single_threshold"})
    df = pd.concat([v1, v2], ignore_index=True)
    df.to_csv(OUT / "bench.csv", index=False)
    names = {"none": "no feedback", "v1_single_threshold": "version 1", "v2_hysteresis": "version 2"}
    L = ["# Version 2 (hysteresis) vs version 1 on the closed-loop bench", "",
         "Left calf weak from t = 0, 90 s, test seeds 0, 4-7, bench response (0.10 strength per correct vibration, 0.35 s).",
         "R1 never falls; R3 never vibrates the weak foot; R4 from 60 s the 5-stride rolling load asymmetry stays within",
         "10 points of the healthy walker.", "",
         "| calf strength | setup | falls | vibrations per run | final strength | load asymmetry last 15 s | R3 held | R4 held |",
         "|---|---|---|---|---|---|---|---|"]
    for st in STRENGTHS:
        for setup in names:
            g = df[(df.setup == setup) & (df.strength == st)]
            L.append(f"| {st:.2f} | {names[setup]} | {int(g.fell.sum())}/{len(g)} | {g.vib_total.mean():.1f} | "
                     f"{g.final_strength.mean():.2f} | {g.load_symmetry_last_15s.mean():+.1f} | "
                     f"{int((g.rho3 > 0).sum())}/{len(g)} | {int((g.rho4 > 0).sum())}/{len(g)} |")
    weak = df[df.strength < 1.0]
    L += ["", "Weakened runs (strength 0.5-0.25, 20 per setup):", "",
          "| setup | falls | R4 held | weak foot vibrated (R3 violations) | vibrations per run |", "|---|---|---|---|---|"]
    for setup in names:
        g = weak[weak.setup == setup]
        L.append(f"| {names[setup]} | {int(g.fell.sum())}/{len(g)} | {int((g.rho4 > 0).sum())}/{len(g)} | "
                 f"{int(g.vib_weak_foot.sum())} | {g.vib_total.mean():.1f} |")
    h = df[(df.strength == 1.0) & (df.setup != "none")]
    L += ["", "Healthy walker (strength 1.0, R2): " + "; ".join(
        f"{names[s]}: {int((g.vib_total == 0).sum())}/{len(g)} runs without vibration" for s, g in h.groupby("setup")), ""]
    (OUT / "bench.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
