"""Compare the falsification of the load-symmetry policy with both versions of the STL monitor.

    python3 stl_monitor/experiments/symmetry_falsification/make_figures.py

Needs only pandas, numpy and matplotlib (not the simulator): it reads the three falsification_*.csv
files in git. Same style as the STL monitor's figures (robustness maps blue = held, red = violated, x).
Writes results/symmetry_falsification/figures/fig_falsification_{r4,r1}_three_policies.png and
results/symmetry_falsification/comparison.{md,json}.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]  # stl_monitor/
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "v1_single_threshold"))

import make_figures as style  # noqa: E402  (version 1's figure module: colours, fonts, diverging map)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import TwoSlopeNorm  # noqa: E402

RES = ROOT / "results"
OUT = RES / "symmetry_falsification"
FIG = OUT / "figures"
POLICIES = (("STL monitor v1", RES / "v1_single_threshold" / "sim"),
            ("STL monitor v2", RES / "v2_hysteresis" / "sim"),
            ("Load symmetry", OUT / "sim"))


def load():
    return [(name, pd.read_csv(d / "falsification_grid.csv"), pd.read_csv(d / "falsification_r2.csv"),
             pd.read_csv(d / "falsification_confirm.csv"), json.loads((d / "falsification.json").read_text()))
            for name, d in POLICIES]


def heatmaps(data, rho, figsize=None, title=True, fname=None, short=False):
    S, G, D = (sorted(data[0][1][c].unique()) for c in ("strength", "gain", "delay"))
    lo, hi = (-0.02, 0.12) if rho == "rho1" else (-10.0, 10.0)
    norm = TwoSlopeNorm(vmin=lo, vcenter=0.0, vmax=hi)
    fig, axs = plt.subplots(len(data), len(D), figsize=figsize or (7.2, 2.05 * len(data) + 0.6), sharey=True, sharex=True)
    for i, (name, grid, *_rest) in enumerate(data):
        for j, d in enumerate(D):
            ax = axs[i, j]
            M = np.array([[grid[np.isclose(grid.strength, s) & np.isclose(grid.gain, g) & np.isclose(grid.delay, d)][rho].iloc[0]
                           for g in G] for s in S])
            im = ax.imshow(np.clip(M, lo, hi), cmap=style.DIVERGING, norm=norm, origin="lower", aspect="auto")
            for a in range(len(S)):
                for b in range(len(G)):
                    if M[a, b] <= 0:
                        ax.plot(b, a, marker="x", ms=5, color="white", mew=1.3)
            ax.set_xticks(range(len(G)))
            ax.set_xticklabels([f"{g:.2f}" for g in G])
            ax.set_yticks(range(len(S)))
            ax.set_yticklabels([f"{s:.2f}" for s in S])
            ax.grid(False)
            if i == 0:
                ax.set_title(f"reaction delay {d:.2f} s", loc="left")
            if i == len(data) - 1:
                ax.set_xlabel("response gain per cue")
            if j == 0:
                ax.set_ylabel(f"{name.replace('STL monitor ', 'STL ') if short else name}\ncalf strength")
    cb = fig.colorbar(im, ax=axs.ravel().tolist(), fraction=0.025, pad=0.02)
    cb.set_ticks([-0.02, 0.0, 0.04, 0.08, 0.12] if rho == "rho1" else [-10, -5, 0, 5, 10])
    cb.set_label("R1 margin (m)" if rho == "rho1" else "R4 margin (points)", fontsize=7, color=style.INK2)
    cb.outline.set_visible(False)
    counts = ", ".join(f"{name} {int((grid[rho] <= 0).sum())}/{len(grid)}" for name, grid, *_r in data)
    what = "R1 (never falls)" if rho == "rho1" else "R4 (the walk settles)"
    if title:
        fig.suptitle(f"Falsification grid (seed 0), same campaign for all three policies. {what} violated in: {counts}.\n"
                     "Red = violated (x), blue = held.", x=0.02, ha="left", fontsize=8.5, y=1.01)
    FIG.mkdir(parents=True, exist_ok=True)
    fname = fname or f"fig_falsification_{'r1' if rho == 'rho1' else 'r4'}_three_policies.png"
    fig.savefig(FIG / fname)
    plt.close(fig)
    print("wrote", FIG / fname)


def table(data):
    rows = []
    for name, grid, r2, conf, js in data:
        rows.append(dict(policy=name,
                         r4_violated_cells=int((grid.rho4 <= 0).sum()), r1_violated_cells=int((grid.rho1 <= 0).sum()),
                         cells=int(len(grid)),
                         healthy_walks_cued=int((r2.vib_total > 0).sum()), healthy_walks=int(len(r2)),
                         r3_violations=int(js["r3_violations"]), r3_runs=int(js["r3_runs"]),
                         total_runs=int(js["runs"])))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "comparison.json").write_text(json.dumps(rows, indent=1))
    L = ["# Falsification: load symmetry vs the STL monitor", "",
         "Same campaign for all three (stl_monitor/gaitmon/falsification.py): 80-cell grid over calf strength "
         "{0.2, 0.25, 0.3, 0.4, 0.5} x response gain {0.02, 0.04, 0.07, 0.10} x reaction delay {0.35, 0.7, 1.1, 1.5 s} "
         "(seed 0), 20 healthy walks (seeds 100-119), Nelder-Mead chains, confirmation on seeds 11-15.", "",
         "| policy | R4 violated (grid cells) | R1 violated (grid cells) | healthy walks cued (R2) | wrong-leg cues (R3) | runs |",
         "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['policy']} | {r['r4_violated_cells']} / {r['cells']} | {r['r1_violated_cells']} / {r['cells']} | "
                 f"{r['healthy_walks_cued']} / {r['healthy_walks']} | {r['r3_violations']} in {r['r3_runs']} runs | {r['total_runs']} |")
    L += ["", "Load symmetry has no robustness of its own: its R2/R3 are scored from the bench's cue log (Boolean). "
          "R1 and R4 are scored the same way for all three, from the simulator's ground truth.", ""]
    (OUT / "comparison.md").write_text("\n".join(L))
    print("\n".join(L))


def main():
    data = load()
    table(data)
    heatmaps(data, "rho4")
    heatmaps(data, "rho1")
    # wide, untitled version for the presentation slide (the slide carries the title and the counts)
    heatmaps(data, "rho4", figsize=(7.9, 4.7), title=False, fname="fig_falsification_r4_three_policies_slide.png", short=True)


if __name__ == "__main__":
    main()
