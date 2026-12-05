"""The team's feedback policies side by side, on the same computer, seeds and measures.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/team_comparison/compare_policies.py [--workers 10]

Policies: no feedback; the STL monitor version 1 (single threshold) and version 2 (hysteresis); the
load-symmetry policy (policies/symmetry.py, unchanged). Every run goes through the test bench's own
loop (test_policy.run) on this computer: simulator results differ slightly between computers, so
numbers from other machines (e.g. the CARC cluster) are not mixed in.

Runs: weak left calf 1.0, 0.5, 0.4, 0.3, 0.25 and weak right calf 0.7 (the bench README's check for a
policy that always cues one side), test seeds 0, 4-7; 20 extra healthy walks (seeds 100-119) for false
cues. Runs that already exist for the STL monitor are reused; the missing ones are run here.
"Settles" (R4) is re-scored for every run with one healthy reference (version 2's 10-walk value).

Writes stl_monitor/results/team_comparison/: runs.csv, comparison.md, comparison.json and
fig_team_comparison.png; raw runs in stl_monitor/results/team_comparison/runs/ (not in git).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]          # stl_monitor/
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "v1_single_threshold"))

import pandas as pd  # noqa: E402

from gaitmon import requirements as R  # noqa: E402
from gaitmon.simrun import run_many  # noqa: E402

RES = ROOT / "results"
OUT = RES / "team_comparison"
RUNS = OUT / "runs"
V1, V2 = RES / "v1_single_threshold" / "sim", RES / "v2_hysteresis" / "sim"
LEFT = (1.0, 0.5, 0.4, 0.3, 0.25)
SEEDS = (0, 4, 5, 6, 7)
HEALTHY_SEEDS = tuple(range(100, 120))
NAMES = {"none": "No feedback", "stl_v1": "STL monitor v1", "stl_v2": "STL monitor v2", "symmetry": "Load-symmetry policy"}


def rescore_r4(run_dir: pathlib.Path, healthy: float, fell: bool) -> float:
    sig = pd.read_csv(run_dir / "r4_signal.csv")
    late = sig[sig.t >= R.SETTLE_FROM_S].rolling_load_asymmetry
    return -R.SETTLE_BAND if fell or late.empty else float((R.SETTLE_BAND - (late - healthy).abs()).min())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    cal1, cal2 = json.loads((V1 / "calibration.json").read_text()), json.loads((V2 / "calibration.json").read_text())
    h = cal2["healthy_load_asymmetry"]
    params = {"stl_v1": ("stl", cal1["monitor"]), "stl_v2": ("hyst", cal2["monitor"]), "symmetry": ("symmetry", None), "none": ("none", None)}

    # what already exists for the STL monitor and no feedback (weak left calf, healthy R2 walks)
    existing = []
    for setup, folder, prefix in (("none", V1 / "runs" / "bench", "none"), ("stl_v1", V1 / "runs" / "bench", "stl"),
                                  ("stl_v2", V2 / "runs" / "bench", "hyst")):
        for st in LEFT:
            for seed in SEEDS:
                existing.append((setup, "left", st, seed, folder / f"{prefix}_s{st:.2f}_seed{seed}"))
    for setup, folder in (("stl_v1", V1 / "runs" / "falsify" / "r2"), ("stl_v2", V2 / "runs" / "falsify" / "r2")):
        for seed in HEALTHY_SEEDS:
            existing.append((setup, "healthy", 1.0, seed, folder / f"seed{seed}"))

    # what has to be run here
    specs = []

    def add(setup, side, st, seed, group):
        kind, p = params[setup]
        rid = f"{setup}_{group}_s{st:.2f}_seed{seed}"
        specs.append(dict(id=rid, out=str(RUNS / rid), policy=kind, params=p, strength=st, side="left" if side == "healthy" else side,
                          seed=seed, seconds=90.0, gain=0.10, delay=0.35, healthy=h, setup=setup, group=side))
    for seed in SEEDS:
        for st in LEFT:
            add("symmetry", "left", st, seed, "left")
        for setup in ("none", "stl_v1", "stl_v2", "symmetry"):
            add(setup, "right", 0.7, seed, "right")
    for seed in HEALTHY_SEEDS:
        add("symmetry", "healthy", 1.0, seed, "healthy")
    meta = {s["id"]: s for s in specs}
    done = run_many(specs, workers=a.workers,
                    on_result=lambda r: print(f"{r['id']:34s} fell={int(r['fell'])} cues={r['bench_cues']} rho4={r['rho4']:+.1f}", flush=True))

    rows = []
    for r in done:
        s = meta[r["id"]]
        rows.append(dict(setup=s["setup"], group=s["group"], strength=r["strength"], seed=r["seed"], fell=r["fell"],
                         cues=r["bench_cues"], wrong_cues=r["bench_wrong_cues"], first_cue_s=r.get("first_cue_s"),
                         final_strength=r["final_strength"], load_symmetry_last_15s=r["load_symmetry_last_15s"],
                         settles=rescore_r4(pathlib.Path(s["out"]), h, r["fell"]) > 0))
    for setup, group, st, seed, d in existing:
        r = json.loads((d / "run.json").read_text())
        rows.append(dict(setup=setup, group=group, strength=st, seed=seed, fell=r["fell"], cues=r["bench_cues"],
                         wrong_cues=r["bench_wrong_cues"], first_cue_s=r.get("first_cue_s", r.get("first_vib_s")),
                         final_strength=r["final_strength"], load_symmetry_last_15s=r["load_symmetry_last_15s"],
                         settles=rescore_r4(d, h, r["fell"]) > 0))
    df = pd.DataFrame(rows).sort_values(["group", "setup", "strength", "seed"])
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "runs.csv", index=False)

    order = ["none", "stl_v1", "stl_v2", "symmetry"]
    weak = df[(df.group == "left") & (df.strength < 1.0)]
    summ = {}
    for setup in order:
        w, rt = weak[weak.setup == setup], df[(df.group == "right") & (df.setup == setup)]
        hl = df[(df.group.isin(["healthy"]) | ((df.group == "left") & (df.strength == 1.0))) & (df.setup == setup)]
        summ[setup] = dict(
            weak_runs=len(w), falls=int(w.fell.sum()), settles=int(w.settles.sum()),
            first_cue_s=None if w.first_cue_s.dropna().empty else round(float(w.first_cue_s.dropna().mean()), 1),
            final_strength=round(float(w.final_strength.mean()), 2), cues_per_run=round(float(w.cues.mean()), 1),
            wrong_cues=int(w.wrong_cues.sum()),
            healthy_runs=len(hl), healthy_runs_with_cue=int((hl.cues > 0).sum()),
            right_runs=len(rt), right_falls=int(rt.fell.sum()), right_settles=int(rt.settles.sum()), right_wrong=int(rt.wrong_cues.sum()))
    (OUT / "comparison.json").write_text(json.dumps(dict(healthy_reference=h, policies=summ), indent=1))

    def cell(setup, key, fmt="{}"):
        v = summ[setup][key]
        return "-" if v is None else fmt.format(v)

    L = ["# The team's feedback policies, side by side", "",
         "Same computer, same seeds, same measures; every run through the test bench's own loop. Weak left calf at",
         "0.5, 0.4, 0.3 and 0.25 of full strength (20 walks per policy), 90 s each.", "",
         "| measure | " + " | ".join(NAMES[s] for s in order) + " |", "|---|" + "---|" * len(order),
         "| falls (of 20 weak-leg walks) | " + " | ".join(cell(s, "falls") for s in order) + " |",
         "| walk settles back near normal (of 20) | " + " | ".join(cell(s, "settles") for s in order) + " |",
         "| first cue, seconds after the start | " + " | ".join(cell(s, "first_cue_s") for s in order) + " |",
         "| strength of the weak leg at the end | " + " | ".join(cell(s, "final_strength") for s in order) + " |",
         "| cues per walk | " + " | ".join(cell(s, "cues_per_run") for s in order) + " |",
         "| cues for the wrong leg | " + " | ".join(cell(s, "wrong_cues") for s in order) + " |",
         "| healthy walks with a (false) cue | " + " | ".join(f"{summ[s]['healthy_runs_with_cue']} of {summ[s]['healthy_runs']}" for s in order) + " |",
         "| weak RIGHT calf 0.7: falls / settles (of 5) | " + " | ".join(f"{summ[s]['right_falls']} / {summ[s]['right_settles']}" for s in order) + " |",
         "| weak RIGHT calf 0.7: cues for the wrong leg | " + " | ".join(cell(s, "right_wrong") for s in order) + " |", "",
         f"\"Settles\" = from 60 s on, the 5-stride average load balance stays within 10 points of a healthy walker ({h:+.1f}).",
         "Healthy walks: 5 bench seeds plus 20 extra seeds (100-119).", "",
         "Not shown here because only the STL monitor has them: results on the real insole recordings (13 of 15 correct)",
         "and the falsification campaign (stl_monitor/docs/). The load-symmetry policy needs force in newtons and has not",
         "been run on the real insole, whose sensors give raw counts.", ""]
    (OUT / "comparison.md").write_text("\n".join(L))
    print("\n".join(L))
    figure(summ, order)


def figure(summ, order):
    import make_figures as style  # noqa: PLC0415  (colours and fonts of the other figures)
    import matplotlib.pyplot as plt  # noqa: PLC0415

    colors = {"none": style.GREY, "stl_v1": style.LEFT, "stl_v2": style.AQUA, "symmetry": style.RIGHT}
    panels = (("falls", "Falls\n(of 20 weak-leg walks, lower is better)", 20, "{:d}"),
              ("settles", "Walk settles back near normal\n(of 20, higher is better)", 20, "{:d}"),
              ("first_cue_s", "First cue, seconds\n(lower is better)", 10, "{:.1f}"),
              ("healthy_runs_with_cue", "Healthy walks with a false cue\n(of 25, lower is better)", 25, "{:d}"))
    fig, axs = plt.subplots(1, 4, figsize=(10.0, 3.0))
    for ax, (key, title, top, fmt) in zip(axs, panels):
        for i, s in enumerate(order):
            v = summ[s][key]
            if v is None or (key in ("first_cue_s", "healthy_runs_with_cue") and s == "none"):
                ax.text(i, top * 0.03, "n/a", ha="center", va="bottom", color=style.INK2, fontsize=7)
                continue
            ax.bar(i, v, width=0.62, color=colors[s], zorder=2)
            ax.text(i, v + top * 0.02, fmt.format(v), ha="center", va="bottom", color=style.INK, fontsize=8)
        ax.set_title(title, loc="left", fontsize=8)
        ax.set_ylim(0, top * 1.15)
        ax.set_xlim(-0.6, len(order) - 0.4)
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels(["No\nfeedback", "STL\nv1", "STL\nv2", "Load-\nsymmetry"], fontsize=7)
        ax.grid(axis="x", visible=False)
    fig.suptitle("Feedback policies in the simulator (weak left calf 0.5-0.25, 90 s walks, same seeds and computer)",
                 x=0.01, ha="left", fontsize=9)
    fig.tight_layout()
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "fig_team_comparison.png")
    plt.close(fig)
    print("wrote", OUT / "fig_team_comparison.png")


if __name__ == "__main__":
    main()
