"""Figures for the report, from the result files (run after hw_eval, sim_bench and sim_falsify).

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v1_single_threshold/make_figures.py

Colour by job: left foot = blue, right foot = orange (fixed, every figure, with different marker
shapes so identity never rests on colour alone); no-feedback reference = grey; robustness maps use a
diverging blue (requirement held) / red (violated) scale with a grey midpoint at 0, and violated
cells also carry a cross. Every figure has a table twin in the matching results/v1_single_threshold/*.md file.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

from gaitmon.hardware import CONDITIONS, EXPECTED  # noqa: E402

RES = ROOT / "results" / "v1_single_threshold"
FIG = RES / "figures"
LEFT, RIGHT, AQUA = "#257de0", "#f47230", "#00b894"
GREY, INK, INK2, GRID, AXIS, BAND = "#9c9c9c", "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#efefef"
DIVERGING = LinearSegmentedColormap.from_list("held_violated", ["#ec4647", BAND, "#257de0"])

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"], "font.size": 8,
    "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 0.6,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "grid.linestyle": "-",
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 8, "axes.titlecolor": INK,
    "legend.frameon": False, "legend.fontsize": 7.5, "savefig.dpi": 200, "savefig.bbox": "tight",
    "figure.facecolor": "white", "axes.facecolor": "white",
})


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name)
    plt.close(fig)
    print("wrote", FIG / name)


# ------------------------------------------------------------------------------------- hardware
def hardware_traces():
    st = pd.read_csv(RES / "hardware" / "strides.csv")
    tr = pd.read_csv(RES / "hardware" / "trials.csv")
    tr = tr[tr.method == "stl"]
    folds = {f["fold"]: f for f in json.loads((RES / "hardware" / "folds.json").read_text())}
    fig, axs = plt.subplots(len(CONDITIONS), 3, figsize=(7.2, 9.6), sharex=True)
    for i, c in enumerate(CONDITIONS):
        g_all = st[(st.condition == c) & ~st.warmup]
        lim = max(25.0, float(g_all.d.abs().max()) * 1.1) if len(g_all) else 25.0
        for j, k in enumerate((1, 2, 3)):
            ax = axs[i, j]
            g = g_all[g_all.trial == f"{c}_{k}"].sort_values("k")
            f = folds[k]
            ax.axhspan(-f["c_right"], f["c_left"], color=BAND, lw=0, zorder=0)
            ax.axhline(0, color=AXIS, lw=0.6, zorder=1)
            ax.plot(g.k, g.d, color=INK2, lw=1.0, marker="o", ms=2.5, zorder=2)
            vl, vr = g[g.vib == "left"], g[g.vib == "right"]
            ax.plot(vl.k, vl.d, ls="none", marker="^", ms=7, color=LEFT, mec="white", mew=0.8, zorder=3)
            ax.plot(vr.k, vr.d, ls="none", marker="v", ms=7, color=RIGHT, mec="white", mew=0.8, zorder=3)
            ax.set_ylim(-lim, lim)
            ok = tr[(tr.trial == f"{c}_{k}")].passed.iloc[0]
            ax.set_title(f"{c} {k}  ·  {'passed' if ok else 'failed'}", loc="left", color=INK if ok else "#dc3c3d", pad=3)
            if j == 0:
                ax.set_ylabel("d (points)")
            if i == len(CONDITIONS) - 1:
                ax.set_xlabel("stride")
    h = [plt.Line2D([], [], color=INK2, lw=1, marker="o", ms=2.5, label="heel-down asymmetry minus baseline, d"),
         plt.Line2D([], [], ls="none", marker="^", ms=7, color=LEFT, label="vibrate LEFT foot"),
         plt.Line2D([], [], ls="none", marker="v", ms=7, color=RIGHT, label="vibrate RIGHT foot"),
         matplotlib.patches.Patch(color=BAND, label="balanced zone, |d| <= c (fitted without this trial)")]
    fig.legend(handles=h, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.035))
    fig.suptitle("Insole recordings replayed live through the STL monitor (each trial tested in the fold that left it out)",
                 y=1.06, fontsize=9)
    fig.tight_layout(h_pad=0.6, w_pad=0.6)
    save(fig, "fig_hw_traces.png")


def hardware_separation():
    st = pd.read_csv(RES / "hardware" / "strides.csv")
    folds = {f["fold"]: f for f in json.loads((RES / "hardware" / "folds.json").read_text())}
    st = st[~st.warmup].copy()
    st["dc"] = [d / folds[f]["c_left"] for d, f in zip(st.d, st.fold)]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    ax.axhspan(-1, 1, color=BAND, lw=0, zorder=0)
    rng = np.random.default_rng(0)
    for i, c in enumerate(CONDITIONS):
        g = st[st.condition == c]
        x = i + rng.uniform(-0.18, 0.18, len(g))
        ax.plot(x, g.dc, ls="none", marker="o", ms=3.5, color=LEFT, alpha=0.75, mec="white", mew=0.4)
        ax.plot([i - 0.28, i + 0.28], [g.dc.mean()] * 2, color=INK, lw=1.5)
    ax.set_xticks(range(len(CONDITIONS)))
    ax.set_xticklabels([f"{c}\n(expect {EXPECTED[c] or 'none'})" for c in CONDITIONS])
    ax.set_ylabel("d / c  (threshold units)")
    ax.set_xlim(-0.5, len(CONDITIONS) - 0.5)
    ax.text(len(CONDITIONS) - 0.42, 1.0, "+c", ha="left", va="center", color=INK2, fontsize=7, clip_on=False)
    ax.text(len(CONDITIONS) - 0.42, -1.0, "-c", ha="left", va="center", color=INK2, fontsize=7, clip_on=False)
    ax.set_title("Per-stride heel-down asymmetry by condition, in units of the learned threshold (dots: strides; bar: mean).\n"
                 "A foot is vibrated when 3 strides in a row are beyond the band on the same side.", loc="left")
    ax.grid(axis="x", visible=False)
    save(fig, "fig_hw_separation.png")


# ------------------------------------------------------------------------------------ simulator
def sim_closed_loop():
    runs = RES / "sim" / "runs" / "bench"
    cal = json.loads((RES / "sim" / "calibration.json").read_text())
    h = cal["healthy_load_asymmetry"]
    bench = pd.read_csv(RES / "sim" / "bench.csv")

    def rescued_seed(s):  # first test seed at this level that falls without feedback and not with it
        for seed in (0, 4, 5, 6, 7):
            a = bench[(bench.setup == "none") & np.isclose(bench.strength, s) & (bench.seed == seed)]
            b = bench[(bench.setup == "stl") & np.isclose(bench.strength, s) & (bench.seed == seed)]
            if len(a) and len(b) and a.fell.iloc[0] and not b.fell.iloc[0]:
                return seed
        return 0

    fig, axs = plt.subplots(2, 2, figsize=(7.2, 4.6), sharex=True)
    for j, (s, seed) in enumerate(((0.5, 0), (0.25, rescued_seed(0.25)))):
        for setup, color, lab in (("none", GREY, "no feedback"), ("stl", LEFT, "STL monitor")):
            d = runs / f"{setup}_s{s:.2f}_seed{seed}"
            tl, sig = pd.read_csv(d / "timeline.csv"), pd.read_csv(d / "r4_signal.csv")
            run = json.loads((d / "run.json").read_text())
            axs[0, j].plot(tl.Time, tl.calf_strength, color=color, lw=1.5, label=lab)
            axs[1, j].plot(sig.t, sig.rolling_load_asymmetry, color=color, lw=1.2, label=lab)
            if run["fell"]:
                axs[1, j].plot(sig.t.iloc[-1], sig.rolling_load_asymmetry.iloc[-1], marker="X", ms=8, color=color, mec="white")
                axs[1, j].annotate(f"{lab}: falls at {run['walked_s']:.0f} s", (sig.t.iloc[-1], sig.rolling_load_asymmetry.iloc[-1]),
                                   xytext=(8, 6 if setup == "stl" else 4), textcoords="offset points", color=INK2, fontsize=7)
            if setup == "stl":
                v = pd.read_csv(d / "vibrations.csv")
                axs[0, j].plot(v.t, [1.06] * len(v), ls="none", marker="v", ms=6, color=RIGHT, mec="white", mew=0.6,
                               label="vibrate RIGHT (overloaded) foot")
        axs[1, j].axhspan(h - 10, h + 10, xmin=60 / 90, xmax=1.0, color=BAND, lw=0, zorder=0)
        axs[1, j].axhline(h, color=AXIS, lw=0.6)
        axs[1, j].text(61, h + 9.5, "R4 band\nfrom 60 s", color=INK2, fontsize=7, va="top")
        axs[1, j].text(1, h + 0.8, "healthy walker", color=INK2, fontsize=7, va="bottom")
        axs[0, j].set_title(f"left calf strength {s:.2f} at the start (seed {seed})", loc="left")
        axs[0, j].set_ylim(0, 1.12)
        axs[1, j].set_xlabel("time (s)")
        axs[1, j].set_xlim(0, 90)
    axs[0, 0].set_ylabel("left calf strength")
    axs[1, 0].set_ylabel("load asymmetry, 5-stride mean\n(ground truth, points)")
    axs[0, 1].legend(loc="lower right")
    fig.tight_layout()
    save(fig, "fig_sim_closed_loop.png")


def sim_bench():
    df = pd.read_csv(RES / "sim" / "bench.csv")
    cal = json.loads((RES / "sim" / "calibration.json").read_text())
    h = cal["healthy_load_asymmetry"]
    levels = [1.0, 0.5, 0.4, 0.3, 0.25]
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    ax.axhspan(h - 10, h + 10, color=BAND, lw=0, zorder=0)
    setups = (("none", GREY, "o", "no feedback"), ("stl", LEFT, "^", "STL monitor"),
              ("stl_hardware_c", AQUA, "s", "STL monitor, insole threshold"))
    for k, (setup, color, mk, lab) in enumerate(setups):
        for i, s in enumerate(levels):
            g = df[(df.setup == setup) & (np.isclose(df.strength, s))]
            x = i + (k - 1) * 0.25 + np.linspace(-0.06, 0.06, len(g))
            y = g.final_rolling_load_asymmetry
            ok = ~g.fell
            ax.plot(x[ok.values], y[ok], ls="none", marker=mk, ms=5, color=color, mec="white", mew=0.5,
                    label=lab if i == 0 else None)
            ax.plot(x[~ok.values], y[~ok], ls="none", marker="X", ms=7, color=color, mec="white", mew=0.5,
                    label=f"{lab}: fell" if (i == len(levels) - 1 and (~ok).any()) else None)
    ax.set_xticks(range(len(levels)))
    ax.set_xticklabels([f"{s:.2f}" for s in levels])
    ax.set_xlabel("left calf strength at the start")
    ax.set_ylabel("load asymmetry at the end\n(5-stride mean, points)")
    ax.text(len(levels) - 0.55, h + 10.5, "healthy walker +- 10 (R4 band)", ha="right", va="bottom", color=INK2, fontsize=7)
    ax.set_title("Closed-loop bench: 5 seeds per level, 90 s (X = the run ended in a fall; value at the fall)", loc="left")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower left", ncol=2)
    save(fig, "fig_sim_bench.png")


def sim_falsification():
    grid = pd.read_csv(RES / "sim" / "falsification_grid.csv")
    S = sorted(grid.strength.unique())
    G = sorted(grid.gain.unique())
    D = sorted(grid.delay.unique())
    fig, axs = plt.subplots(2, len(D), figsize=(7.2, 4.4), sharey=True, sharex=True)
    # R1: a fall ends the run just below 0.7 m (about -0.01), so its red end is short; R4 is symmetric.
    for i, (rho, lab, lo, hi) in enumerate((("rho1", "R1 margin (m)", -0.02, 0.12), ("rho4", "R4 margin (points)", -10.0, 10.0))):
        norm = TwoSlopeNorm(vmin=lo, vcenter=0.0, vmax=hi)
        for j, d in enumerate(D):
            ax = axs[i, j]
            M = np.array([[grid[(np.isclose(grid.strength, s)) & (np.isclose(grid.gain, g)) & (np.isclose(grid.delay, d))][rho].iloc[0]
                           for g in G] for s in S])
            im = ax.imshow(np.clip(M, lo, hi), cmap=DIVERGING, norm=norm, origin="lower", aspect="auto")
            for a in range(len(S)):
                for b in range(len(G)):
                    if M[a, b] <= 0:
                        ax.plot(b, a, marker="x", ms=6, color="white", mew=1.4)
            ax.set_xticks(range(len(G)))
            ax.set_xticklabels([f"{g:.2f}" for g in G])
            ax.set_yticks(range(len(S)))
            ax.set_yticklabels([f"{s:.2f}" for s in S])
            ax.grid(False)
            if i == 0:
                ax.set_title(f"reaction delay {d:.2f} s", loc="left")
            if i == 1:
                ax.set_xlabel("response gain per cue")
            if j == 0:
                ax.set_ylabel("left calf strength")
        cb = fig.colorbar(im, ax=axs[i, :].tolist(), fraction=0.025, pad=0.02)
        cb.set_ticks([-0.02, 0.0, 0.04, 0.08, 0.12] if rho == "rho1" else [-10, -5, 0, 5, 10])
        cb.set_label(lab, fontsize=7, color=INK2)
        cb.outline.set_visible(False)
    fig.suptitle("Falsification grid (seed 0). Top: R1 never falls (lowest pelvis height - 0.7 m). Bottom: R4 settles\n"
                 "(points inside the +-10 band, worst stride after 60 s). Blue = held with margin; red = violated, also marked x.",
                 x=0.02, ha="left", fontsize=8.5, y=1.02)
    save(fig, "fig_falsification.png")


def main():
    hardware_traces()
    hardware_separation()
    for f, need in ((sim_closed_loop, "sim/runs/bench/stl_s0.25_seed0/run.json"), (sim_bench, "sim/bench.csv"),
                    (sim_falsification, "sim/falsification_grid.csv")):
        if (RES / need).exists():
            f()
        else:
            print("skipped", f.__name__, "(missing", need + ")")


if __name__ == "__main__":
    main()
