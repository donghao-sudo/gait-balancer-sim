"""One table comparing version 1 (single threshold), version 2 (hysteresis) and the machine-learning
baseline (logistic regression, insole recordings only) on every test.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v2_hysteresis/compare.py

Reads the result files of both versions (run their scripts first). Writes
results/v2_hysteresis/comparison.md and comparison.json.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

R1D, R2D = ROOT / "results" / "v1_single_threshold", ROOT / "results" / "v2_hysteresis"


def main():
    # insole recordings
    t_all = pd.read_csv(R1D / "hardware" / "trials.csv")
    t1 = t_all[t_all.method == "stl"]
    t_ml = t_all[t_all.method == "logistic_regression"]  # ML baseline, same folds (insole recordings only)
    t2 = pd.read_csv(R2D / "hardware" / "trials.csv")
    hw = {}
    for v, t in (("v1", t1), ("v2", t2), ("ml", t_ml)):
        main_ = t[t.category != "heavy"]
        hw[v] = dict(main=f"{int(main_.passed.sum())}/{len(main_)}",
                     balanced=f"{int(t[t.category == 'balanced'].passed.sum())}/{(t.category == 'balanced').sum()}",
                     longer=f"{int(t[t.category == 'longer'].passed.sum())}/{(t.category == 'longer').sum()}",
                     heavy=f"{int(t[t.category == 'heavy'].passed.sum())}/{(t.category == 'heavy').sum()}")
    # closed-loop bench (weakened runs, strengths 0.5-0.25)
    b = pd.read_csv(R2D / "sim" / "bench.csv")
    bench = {}
    for v, setup in (("none", "none"), ("v1", "v1_single_threshold"), ("v2", "v2_hysteresis")):
        g = b[(b.setup == setup) & (b.strength < 1.0)]
        h = b[(b.setup == setup) & (b.strength == 1.0)]
        bench[v] = dict(falls=f"{int(g.fell.sum())}/{len(g)}", r4=f"{int((g.rho4 > 0).sum())}/{len(g)}",
                        vib=round(float(g.vib_total.mean()), 1), final_strength=round(float(g.final_strength.mean()), 2),
                        asym_mild=round(float(g[g.strength >= 0.3].load_symmetry_last_15s.mean()), 1),
                        weak_foot=int(g.vib_weak_foot.sum()), healthy_quiet=f"{int((h.vib_total == 0).sum())}/{len(h)}")
    # falsification
    f1 = json.loads((R1D / "sim" / "falsification.json").read_text())
    f2 = json.loads((R2D / "sim" / "falsification.json").read_text())
    fal = {}
    for v, f in (("v1", f1), ("v2", f2)):
        fal[v] = dict(r2=f"{f['r2']['vibrating_runs']}/{f['r2']['runs']} runs ({f['r2']['vibrations']} vibrations)",
                      r1_grid=f"{f['grid_violations']['rho1']}/{f['grid_violations']['cells']}",
                      r4_grid=f"{f['grid_violations']['rho4']}/{f['grid_violations']['cells']}",
                      r3=f"{f['r3_violations']} in {f['r3_runs']} runs", runs=f["runs"],
                      r4_mildest=f["worst"]["rho4"].get("mildest_violation"), r1_mildest=f["worst"]["rho1"].get("mildest_violation"))
    c1 = json.loads((R1D / "checks.json").read_text())
    c2 = json.loads((R2D / "checks.json").read_text())
    out = dict(hardware=hw, bench=bench, falsification=fal,  # hardware['ml'] = ML baseline
               checks=dict(v1=dict(traces=c1["traces"], held=min(v["held"] for v in c1["properties"].values())),
                           v2=dict(traces=c2["traces"], held=min(v["held"] for v in c2["properties"].values()),
                                   mismatches=c2["episode_state_mismatches"])))
    (R2D / "comparison.json").write_text(json.dumps(out, indent=1, default=str))

    def mild(m):
        return "none found" if not m else f"strength {m['strength']:.2f}, gain {m['gain']:.3f}, delay {m['delay']:.2f} s"

    L = ["# Version 1 (single threshold) vs version 2 (hysteresis), with the machine-learning baseline", "",
         "| test | version 1 | version 2 | ML baseline (logistic regression) |", "|---|---|---|---|",
         f"| **insole recordings**: main result (balanced + longer stance) | {hw['v1']['main']} | {hw['v2']['main']} | {hw['ml']['main']} |",
         f"| insole: balanced walking without vibration | {hw['v1']['balanced']} | {hw['v2']['balanced']} | {hw['ml']['balanced']} |",
         f"| insole: longer stance, correct foot | {hw['v1']['longer']} | {hw['v2']['longer']} | {hw['ml']['longer']} |",
         f"| insole: carried weight (hard) | {hw['v1']['heavy']} | {hw['v2']['heavy']} | {hw['ml']['heavy']} |",
         f"| **bench** (20 weakened runs, strength 0.5-0.25): falls (no feedback: {bench['none']['falls']}) | {bench['v1']['falls']} | {bench['v2']['falls']} | - |",
         f"| bench: R4 held, walk settles near healthy (no feedback: {bench['none']['r4']}) | {bench['v1']['r4']} | {bench['v2']['r4']} | - |",
         f"| bench: final calf strength (no feedback: {bench['none']['final_strength']:.2f}) | {bench['v1']['final_strength']:.2f} | {bench['v2']['final_strength']:.2f} | - |",
         f"| bench: load asymmetry, last 15 s, strength 0.5-0.3 (healthy about -6; no feedback {bench['none']['asym_mild']:+.1f}) | "
         f"{bench['v1']['asym_mild']:+.1f} | {bench['v2']['asym_mild']:+.1f} | - |",
         f"| bench: vibrations per run | {bench['v1']['vib']} | {bench['v2']['vib']} | - |",
         f"| bench: healthy walker never vibrated | {bench['v1']['healthy_quiet']} | {bench['v2']['healthy_quiet']} | - |",
         f"| bench: weak foot vibrated (R3) | {bench['v1']['weak_foot']} | {bench['v2']['weak_foot']} | - |",
         f"| **falsification** ({fal['v1']['runs']} / {fal['v2']['runs']} runs): healthy runs with a false vibration (R2) | {fal['v1']['r2']} | {fal['v2']['r2']} | - |",
         f"| falsification: grid cells where the walker falls (R1) | {fal['v1']['r1_grid']} | {fal['v2']['r1_grid']} | - |",
         f"| falsification: grid cells where the walk does not settle (R4) | {fal['v1']['r4_grid']} | {fal['v2']['r4_grid']} | - |",
         f"| falsification: mildest R4 counterexample | {mild(fal['v1']['r4_mildest'])} | {mild(fal['v2']['r4_mildest'])} | - |",
         f"| falsification: weak foot vibrated (R3) | {fal['v1']['r3']} | {fal['v2']['r3']} | - |",
         f"| **rtamt**: traces on which every property held | {out['checks']['v1']['held']}/{out['checks']['v1']['traces']} | "
         f"{out['checks']['v2']['held']}/{out['checks']['v2']['traces']} ({out['checks']['v2']['mismatches']} episode-state mismatches) | - |", "",
         "The ML baseline was evaluated only on the insole recordings, on the same 3 folds, and was trained on",
         "labelled examples of every condition (the STL policies never see imbalanced walking). It was not run",
         "in the simulator, so it has no closed-loop or falsification results.", ""]
    (R2D / "comparison.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
