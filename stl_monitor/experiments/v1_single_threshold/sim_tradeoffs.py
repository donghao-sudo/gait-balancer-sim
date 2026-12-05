"""What-ifs behind the falsification results: two design parameters that trade one requirement for
another. The system itself keeps a 4-stride wait and the learned threshold; these runs only explain it.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v1_single_threshold/sim_tradeoffs.py [--workers 10]

1. Wait between vibrations (P1, no chattering) against not falling (R1): calf strength 0.25 and 0.3,
   wait 1, 2, 3, 4 strides. Each correct vibration restores only 0.10 strength, so a long wait can
   let a severely weak walker fall first.
2. Threshold c against no false alarms (R2) and settling (R4): c = the learned value (tightest + 25 %),
   the tightest value, and 3/4 and 1/2 of it, on the healthy walker (R2) and at calf strength 0.5 and
   0.3 (R4). A wider c stops vibrating earlier and leaves residual asymmetry; a narrower c keeps going
   but comes closer to vibrating a healthy walker.

Test seeds 0, 4-7, bench response (gain 0.10, delay 0.35 s). Writes results/v1_single_threshold/sim/tradeoffs.csv and
results/v1_single_threshold/sim/tradeoffs.md; raw runs in results/v1_single_threshold/sim/runs/tradeoffs/ (not in git).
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

OUT = ROOT / "results" / "v1_single_threshold" / "sim"
RUNS = OUT / "runs" / "tradeoffs"
SEEDS = (0, 4, 5, 6, 7)
GAPS = (1, 2, 3, 4)
GAP_STRENGTHS = (0.25, 0.3)
C_STRENGTHS = (1.0, 0.5, 0.3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    cal = json.loads((OUT / "calibration.json").read_text())
    mon = cal["monitor"]
    tight = max(cal["thresholds"]["tight_left"], cal["thresholds"]["tight_right"])
    c_values = {"learned": mon["c_left"], "tightest": tight, "3/4 tightest": 0.75 * tight, "1/2 tightest": 0.5 * tight}
    specs = []
    common = dict(policy="stl", seconds=90.0, gain=0.10, delay=0.35, healthy=cal["healthy_load_asymmetry"])
    for gap in GAPS:
        for st in GAP_STRENGTHS:
            for seed in SEEDS:
                rid = f"gap{gap}_s{st:.2f}_seed{seed}"
                specs.append(dict(common, id=rid, out=str(RUNS / rid), params=dict(mon, gap=gap), strength=st, seed=seed,
                                  study="gap", gap=gap, c_name="learned", c=mon["c_left"]))
    for name, c in c_values.items():
        for st in C_STRENGTHS:
            for seed in SEEDS:
                rid = f"c{c:.2f}_s{st:.2f}_seed{seed}"
                specs.append(dict(common, id=rid, out=str(RUNS / rid), params=dict(mon, c_left=c, c_right=c), strength=st,
                                  seed=seed, study="threshold", gap=mon["gap"], c_name=name, c=c))
    meta = {s["id"]: s for s in specs}
    df = pd.DataFrame(run_many(specs, workers=a.workers))
    for k in ("study", "gap", "c_name", "c"):
        df[k] = [meta[i][k] for i in df.id]
    df.to_csv(OUT / "tradeoffs.csv", index=False)
    L = ["# What-ifs: design parameters that trade one requirement for another", "",
         "Test seeds 0, 4-7, bench response (0.10 strength per correct vibration, 0.35 s delay). The system keeps",
         f"a 4-stride wait and the learned threshold c = {mon['c_left']:.1f} points; these runs only explain the trade-offs.", "",
         "## Wait between vibrations (P1) vs falls (R1)", "",
         "| wait (strides) | calf strength | falls | vibrations per run | final strength |", "|---|---|---|---|---|"]
    for gap in GAPS:
        for st in GAP_STRENGTHS:
            g = df[(df.study == "gap") & (df.gap == gap) & (df.strength == st)]
            L.append(f"| {gap} | {st:.2f} | {int(g.fell.sum())}/{len(g)} | {g.vib_total.mean():.1f} | {g.final_strength.mean():.2f} |")
    L += ["", "## Threshold c vs false alarms (R2) and settling (R4)", "",
          "| threshold | c (points) | healthy walker: runs with a vibration (R2) | closest approach rho2 | "
          "strength 0.5: R4 held / final strength | strength 0.3: R4 held / falls |", "|---|---|---|---|---|---|"]
    for name, c in c_values.items():
        g = df[(df.study == "threshold") & (df.c_name == name)]
        h, s5, s3 = g[g.strength == 1.0], g[g.strength == 0.5], g[g.strength == 0.3]
        L.append(f"| {name} | {c:.1f} | {int((h.vib_total > 0).sum())}/{len(h)} | {h.rho2.min():+.1f} | "
                 f"{int((s5.rho4 > 0).sum())}/{len(s5)} / {s5.final_strength.mean():.2f} | "
                 f"{int((s3.rho4 > 0).sum())}/{len(s3)} / {int(s3.fell.sum())}/{len(s3)} |")
    L.append("")
    (OUT / "tradeoffs.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
