"""Closed-loop runs on the test bench's standard levels: left calf strength 1.0, 0.5, 0.4, 0.3, 0.25,
test seeds 0, 4, 5, 6, 7, 90 s, bench wearer response (gain 0.10, delay 0.35 s).

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v1_single_threshold/sim_bench.py [--workers 10]

Three setups per level: no feedback (the bench's baseline), the STL monitor with the walker's own
calibration, and the STL monitor with the threshold learned on the insole recordings (transfer).
Writes results/v1_single_threshold/sim/bench.csv and results/v1_single_threshold/sim/bench.md; raw runs in results/v1_single_threshold/sim/runs/bench/ (not in git).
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
RUNS = OUT / "runs" / "bench"
STRENGTHS = (1.0, 0.5, 0.4, 0.3, 0.25)
SEEDS = (0, 4, 5, 6, 7)
SETUPS = {"none": ("none", None), "stl": ("stl", "monitor"), "stl_hardware_c": ("stl", "hardware_transfer")}


def specs(cal: dict) -> list:
    out = []
    for setup, (policy, key) in SETUPS.items():
        for st in STRENGTHS:
            for seed in SEEDS:
                rid = f"{setup}_s{st:.2f}_seed{seed}"
                out.append(dict(id=rid, setup=setup, out=str(RUNS / rid), policy=policy, params=cal[key] if key else None,
                                strength=st, seed=seed, seconds=90.0, gain=0.10, delay=0.35,
                                healthy=cal["healthy_load_asymmetry"]))
    return out


def summarize(df: pd.DataFrame) -> str:
    L = ["# Closed-loop bench runs (left calf weak from t = 0, 90 s, 5 seeds per level)", "",
         "Wearer response as in the bench: a vibration of the overloaded foot (here the healthy right foot, i.e. the",
         "bench cue 'load the left leg') restores 0.10 calf strength after 0.35 s; a vibration of the weak foot does",
         "nothing. Requirements: R1 never falls; R2 no vibration on the healthy walker;",
         "R3 never vibrates the weak foot; R4 from 60 s the 5-stride rolling load asymmetry stays within 10 points of",
         "the healthy walker's value.", "",
         "| setup | calf strength | falls | mean distance (m) | vibrations per run (strong / weak foot) | first vibration (s) | "
         "final strength | load asymmetry last 15 s | R1 held | R3 held | R4 held |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    names = {"none": "no feedback", "stl": "STL monitor", "stl_hardware_c": "STL, insole threshold"}
    for setup in SETUPS:
        for st in STRENGTHS:
            g = df[(df.setup == setup) & (df.strength == st)]
            fv = g.first_vib_s.dropna()
            L.append(f"| {names[setup]} | {st:.2f} | {int(g.fell.sum())}/{len(g)} | {g.distance_m.mean():.0f} | "
                     f"{g.vib_strong_foot.mean():.1f} / {g.vib_weak_foot.mean():.1f} | {fv.mean():.1f} | " if len(fv) else
                     f"| {names[setup]} | {st:.2f} | {int(g.fell.sum())}/{len(g)} | {g.distance_m.mean():.0f} | "
                     f"{g.vib_strong_foot.mean():.1f} / {g.vib_weak_foot.mean():.1f} | - | ")
            L[-1] += (f"{g.final_strength.mean():.2f} | {g.load_symmetry_last_15s.mean():+.1f} | {int((g.rho1 > 0).sum())}/{len(g)} | "
                      f"{int((g.rho3 > 0).sum())}/{len(g)} | {int((g.rho4 > 0).sum())}/{len(g)} |")
    h = df[(df.strength == 1.0) & (df.setup != "none")]
    L += ["", "R2 (healthy walker, strength 1.0): " + "; ".join(
        f"{names[s]}: {int((g.vib_total == 0).sum())}/{len(g)} runs without vibration, closest approach rho2 min {g.rho2.min():+.1f}"
        for s, g in h.groupby("setup"))]
    L += ["", "Load asymmetry is the bench's ground-truth metric, 100 (L - R) / mean of the per-step load impulse",
          "(negative = the weak left leg carries less); the healthy walker sits near -4.", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    cal = json.loads((OUT / "calibration.json").read_text())
    sp = specs(cal)
    setup_of = {s["id"]: s["setup"] for s in sp}

    def show(r):
        print(f"{r['id']:28s} fell={int(r['fell'])} vib strong/weak {r['vib_strong_foot']}/{r['vib_weak_foot']} "
              f"final {r['final_strength']:.2f} rho4 {r['rho4']:+.1f} wall {r['wall_s']}s", flush=True)

    res = run_many(sp, workers=a.workers, on_result=show)
    df = pd.DataFrame(res)
    df.insert(1, "setup", [setup_of[i] for i in df.id])
    df.to_csv(OUT / "bench.csv", index=False)
    md = summarize(df)
    (OUT / "bench.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
