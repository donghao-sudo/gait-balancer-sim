"""Figures comparing version 2 (hysteresis) with version 1 (single threshold).

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v2_hysteresis/make_figures.py

Same style as version 1's figures (imported from experiments/v1_single_threshold/make_figures.py):
no feedback = grey, version 1 = blue, version 2 = aqua; vibration ticks mark the vibrated (right,
overloaded) foot; robustness maps are blue (held) / red (violated, also marked x).
Writes results/v2_hysteresis/figures/*.png.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "v1_single_threshold"))

import make_figures as style  # noqa: E402  (version 1's figure module: colours, fonts, diverging map)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import TwoSlopeNorm  # noqa: E402

RES1 = ROOT / "results" / "v1_single_threshold"
RES2 = ROOT / "results" / "v2_hysteresis"
FIG = RES2 / "figures"
V1C, V2C = style.LEFT, style.AQUA  # version 1 blue (as in its own figures), version 2 aqua


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name)
    plt.close(fig)
    print("wrote", FIG / name)


def closed_loop():
    h = json.loads((RES2 / "sim" / "calibration.json").read_text())["healthy_load_asymmetry"]
    cases = ((0.5, 0), (0.3, 0))
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 4.8), sharex=True)
    for j, (s, seed) in enumerate(cases):
        runs = ((RES1 / "sim" / "runs" / "bench" / f"none_s{s:.2f}_seed{seed}", style.GREY, "no feedback", None),
                (RES1 / "sim" / "runs" / "bench" / f"stl_s{s:.2f}_seed{seed}", V1C, "version 1", 1.12),
                (RES2 / "sim" / "runs" / "bench" / f"hyst_s{s:.2f}_seed{seed}", V2C, "version 2 (hysteresis)", 1.05))
        for d, color, lab, tick_y in runs:
            tl, sig = pd.read_csv(d / "timeline.csv"), pd.read_csv(d / "r4_signal.csv")
            run = json.loads((d / "run.json").read_text())
            axs[0, j].plot(tl.Time, tl.calf_strength, color=color, lw=1.5, label=lab)
            axs[1, j].plot(sig.t, sig.rolling_load_asymmetry, color=color, lw=1.2, label=lab)
            if run["fell"]:
                axs[1, j].plot(sig.t.iloc[-1], sig.rolling_load_asymmetry.iloc[-1], marker="X", ms=8, color=color, mec="white")
                axs[1, j].annotate(f"{lab}: falls at {run['walked_s']:.0f} s", (sig.t.iloc[-1], sig.rolling_load_asymmetry.iloc[-1]),
                                   xytext=(8, 4), textcoords="offset points", color=style.INK2, fontsize=7)
            if tick_y is not None:
                v = pd.read_csv(d / "vibrations.csv")
                axs[0, j].plot(v.t, [tick_y] * len(v), ls="none", marker="v", ms=5.5, color=color, mec="white", mew=0.5)
        axs[1, j].axhspan(h - 10, h + 10, xmin=60 / 90, xmax=1.0, color=style.BAND, lw=0, zorder=0)
        axs[1, j].axhline(h, color=style.AXIS, lw=0.6)
        axs[1, j].text(61, h + 9.5, "R4 band\nfrom 60 s", color=style.INK2, fontsize=7, va="top")
        axs[0, j].set_title(f"left calf strength {s:.2f} at the start (seed {seed})", loc="left")
        axs[0, j].set_ylim(0, 1.18)
        axs[1, j].set_xlabel("time (s)")
        axs[1, j].set_xlim(0, 90)
    axs[0, 0].set_ylabel("left calf strength\n(triangles: vibrations)")
    axs[1, 0].set_ylabel("load asymmetry, 5-stride mean\n(ground truth, points)")
    axs[0, 1].legend(loc="lower right")
    fig.tight_layout()
    save(fig, "fig_v2_closed_loop.png")


def bench():
    df = pd.read_csv(RES2 / "sim" / "bench.csv")
    h = json.loads((RES2 / "sim" / "calibration.json").read_text())["healthy_load_asymmetry"]
    levels = [1.0, 0.5, 0.4, 0.3, 0.25]
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    ax.axhspan(h - 10, h + 10, color=style.BAND, lw=0, zorder=0)
    setups = (("none", style.GREY, "o", "no feedback"), ("v1_single_threshold", V1C, "^", "version 1"),
              ("v2_hysteresis", V2C, "s", "version 2 (hysteresis)"))
    for k, (setup, color, mk, lab) in enumerate(setups):
        for i, s in enumerate(levels):
            g = df[(df.setup == setup) & np.isclose(df.strength, s)]
            x = i + (k - 1) * 0.25 + np.linspace(-0.06, 0.06, len(g))
            ok = ~g.fell.values
            y = g.final_rolling_load_asymmetry.values
            ax.plot(x[ok], y[ok], ls="none", marker=mk, ms=5, color=color, mec="white", mew=0.5, label=lab if i == 0 else None)
            ax.plot(x[~ok], y[~ok], ls="none", marker="X", ms=7, color=color, mec="white", mew=0.5,
                    label=f"{lab}: fell" if (i == len(levels) - 1 and (~ok).any()) else None)
    ax.set_xticks(range(len(levels)))
    ax.set_xticklabels([f"{s:.2f}" for s in levels])
    ax.set_xlabel("left calf strength at the start")
    ax.set_ylabel("load asymmetry at the end\n(5-stride mean, points)")
    ax.text(len(levels) - 0.55, h + 10.5, "healthy walker +- 10 (R4 band)", ha="right", va="bottom", color=style.INK2, fontsize=7)
    ax.set_title("Closed-loop bench, version 1 vs version 2: 5 seeds per level, 90 s (X = fell; value at the fall)", loc="left")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower left", ncol=2)
    save(fig, "fig_v2_bench.png")


def falsification():
    g1 = pd.read_csv(RES1 / "sim" / "falsification_grid.csv")
    g2 = pd.read_csv(RES2 / "sim" / "falsification_grid.csv")
    S, G, D = sorted(g1.strength.unique()), sorted(g1.gain.unique()), sorted(g1.delay.unique())
    rows = (("rho1", g1, "R1, version 1"), ("rho1", g2, "R1, version 2"), ("rho4", g1, "R4, version 1"), ("rho4", g2, "R4, version 2"))
    fig, axs = plt.subplots(4, len(D), figsize=(7.2, 8.2), sharey=True, sharex=True)
    for i, (rho, grid, lab) in enumerate(rows):
        lo, hi = (-0.02, 0.12) if rho == "rho1" else (-10.0, 10.0)
        norm = TwoSlopeNorm(vmin=lo, vcenter=0.0, vmax=hi)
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
            if i == len(rows) - 1:
                ax.set_xlabel("response gain per cue")
            if j == 0:
                ax.set_ylabel(f"{lab}\ncalf strength")
        if i in (1, 3):
            cb = fig.colorbar(im, ax=axs[i - 1:i + 1, :].ravel().tolist(), fraction=0.025, pad=0.02)
            cb.set_ticks([-0.02, 0.0, 0.04, 0.08, 0.12] if rho == "rho1" else [-10, -5, 0, 5, 10])
            cb.set_label("R1 margin (m)" if rho == "rho1" else "R4 margin (points)", fontsize=7, color=style.INK2)
            cb.outline.set_visible(False)
    n1, n2 = int((g1.rho4 <= 0).sum()), int((g2.rho4 <= 0).sum())
    fig.suptitle(f"Falsification grid (seed 0), version 1 vs version 2. R4 violated in {n1}/80 cells (v1) vs {n2}/80 (v2);\n"
                 "R1 violated mostly where the walker falls before any monitor has 3 strides of evidence. Red = violated (x).",
                 x=0.02, ha="left", fontsize=8.5, y=1.01)
    save(fig, "fig_v2_falsification.png")


def main():
    closed_loop()
    bench()
    if (RES2 / "sim" / "falsification_grid.csv").exists():
        falsification()


if __name__ == "__main__":
    main()
