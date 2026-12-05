"""The falsification campaign, shared by every version of the monitor so they are tested the same way.

Searches for the inputs that bring the closed loop (walker + insole + monitor + assumed wearer
response) closest to breaking its requirements (gaitmon/requirements.py), over
    left calf strength 0.2-1.0, wearer response gain 0.02-0.10 (strength restored per correct cue),
    wearer reaction delay 0.35-1.5 s, and the seed.
The right calf is not searched: the walker falls within seconds at 0.4 whatever any policy does.

  R2  20 healthy runs (strength 1.0, seeds 100-119): does the monitor ever vibrate?
  Map 80-run grid: strength {0.2, 0.25, 0.3, 0.4, 0.5} x gain {0.02, 0.04, 0.07, 0.10}
      x delay {0.35, 0.7, 1.1, 1.5 s}, seed 0, plus the same strengths without feedback.
  Refine  Nelder-Mead on R1 and on R4 (2 chains each), started from the least robust grid cells
      that still satisfy the requirement, 24 runs per chain.
  Confirm for each requirement the most violated input and the mildest violation (highest calf
      strength, then strongest and fastest response) on 5 other seeds (11-15), with and without feedback.

R3 (never vibrates the weak foot) is checked on every run with a weak calf.
"""

from __future__ import annotations

import json
import pathlib

import numpy as np
import pandas as pd

from .simrun import run_chains, run_many

BOUNDS = [(0.2, 1.0), (0.02, 0.10), (0.35, 1.5)]
G_STRENGTH = (0.2, 0.25, 0.3, 0.4, 0.5)
G_GAIN = (0.02, 0.04, 0.07, 0.10)
G_DELAY = (0.35, 0.7, 1.1, 1.5)
R2_SEEDS = tuple(range(100, 120))
CONFIRM_SEEDS = (11, 12, 13, 14, 15)
MAXFEV = 24


def campaign(monitor: dict, policy: str, healthy: float, out, runs, workers: int = 10,
             title: str = "Falsification of the closed loop") -> dict:
    """Run the whole campaign for one monitor. `policy` is the simrun policy kind ("stl", "hyst", ...);
    `monitor` its parameters. Writes falsification.{json,md} and falsification_{grid,r2,chains,confirm}.csv
    into `out`; raw runs into `runs`."""
    out, runs = pathlib.Path(out), pathlib.Path(runs)
    out.mkdir(parents=True, exist_ok=True)

    def base(pol=policy, seed=0):
        return dict(policy=pol, params=monitor if pol != "none" else None, seed=seed, seconds=90.0, healthy=healthy)

    def show(r):
        print(f"{r['id']:40s} fell={int(r['fell'])} vib {r['vib_strong_foot']}/{r['vib_weak_foot']} rho1 {r['rho1']:+.3f} "
              f"rho4 {r['rho4']:+.1f} final {r['final_strength']:.2f}", flush=True)

    # R2 and the grid (one batch)
    sp = [dict(base(seed=s), id=f"r2_seed{s}", out=str(runs / "r2" / f"seed{s}"), strength=1.0, gain=0.10, delay=0.35)
          for s in R2_SEEDS]
    for st in G_STRENGTH:
        sp.append(dict(base("none"), id=f"nofb_s{st:.2f}", out=str(runs / "grid" / f"none_s{st:.2f}"), strength=st,
                       gain=0.10, delay=0.35))
        for g in G_GAIN:
            for d in G_DELAY:
                sp.append(dict(base(), id=f"grid_s{st:.2f}_g{g:.2f}_d{d:.2f}",
                               out=str(runs / "grid" / f"s{st:.2f}_g{g:.2f}_d{d:.2f}"), strength=st, gain=g, delay=d))
    res = pd.DataFrame(run_many(sp, workers=workers, on_result=show))
    r2 = res[res.id.str.startswith("r2_")]
    grid = res[res.id.str.startswith("grid_")].copy()
    nofb = res[res.id.str.startswith("nofb_")]
    grid.to_csv(out / "falsification_grid.csv", index=False)
    r2.to_csv(out / "falsification_r2.csv", index=False)

    # Nelder-Mead chains from the least robust cells that still hold
    cfgs = []
    for rho in ("rho1", "rho4"):
        ok = grid[grid[rho] > 0].sort_values(rho)
        for i, (_, row) in enumerate(ok.head(2).iterrows()):
            name = f"nm_{rho}_{i}"
            cfgs.append(dict(name=name, rho=rho, bounds=BOUNDS, x0=[row.strength, row.gain, row.delay], maxfev=MAXFEV,
                             base=base(), out=str(runs / "chains" / name)))
    chains = run_chains(cfgs, workers=len(cfgs)) if cfgs else []
    ch = pd.DataFrame([h for c in chains for h in c["history"]])
    ch.to_csv(out / "falsification_chains.csv", index=False)

    # per requirement: the most violated input and the mildest violation (highest calf strength, then the
    # strongest and fastest response), each confirmed on other seeds with and without feedback
    allruns = pd.concat([grid.assign(chain="grid"), ch], ignore_index=True)
    confirm, worst = [], {}
    for rho in ("rho1", "rho4"):
        bad = allruns[allruns[rho] <= 0]
        cases = {"most_violated": allruns.sort_values(rho).iloc[0]}
        if len(bad):
            cases["mildest_violation"] = bad.sort_values(["strength", "gain", "delay"], ascending=[False, False, True]).iloc[0]
        worst[rho] = {}
        for case, w in cases.items():
            worst[rho][case] = dict(strength=float(w.strength), gain=float(w.gain), delay=float(w.delay), rho=float(w[rho]), id=w.id)
            for s in CONFIRM_SEEDS:
                for pol in (policy, "none"):
                    confirm.append(dict(base(pol, s), id=f"confirm_{rho}_{case}_{pol}_seed{s}",
                                        out=str(runs / "confirm" / f"{rho}_{case}_{pol}_seed{s}"), strength=float(w.strength),
                                        gain=float(w.gain), delay=float(w.delay)))
    conf = pd.DataFrame(run_many(confirm, workers=workers, on_result=show))
    conf["requirement"] = [i.split("_")[1] for i in conf.id]
    conf["case"] = ["most_violated" if "most_violated" in i else "mildest_violation" for i in conf.id]
    conf.to_csv(out / "falsification_confirm.csv", index=False)

    summary = dict(bounds=BOUNDS, grid=dict(strength=G_STRENGTH, gain=G_GAIN, delay=G_DELAY), worst=worst,
                   r2=dict(runs=len(r2), vibrating_runs=int((r2.vib_total > 0).sum()), rho2_min=float(r2.rho2.min()),
                           vibrations=int(r2.vib_total.sum())),
                   r3_violations=int((allruns.rho3 < 0).sum() + (conf[conf.policy == policy].rho3 < 0).sum()),
                   r3_runs=int(len(allruns) + (conf.policy == policy).sum()),
                   grid_violations=dict(rho1=int((grid.rho1 <= 0).sum()), rho4=int((grid.rho4 <= 0).sum()), cells=int(len(grid))),
                   runs=int(len(res) + len(ch) + len(conf)))
    (out / "falsification.json").write_text(json.dumps(summary, indent=1, default=float))
    md = write_md(summary, grid, nofb, ch, conf, r2, out, title, policy)
    print(md)
    return summary


def write_md(summary, grid, nofb, ch, conf, r2, out, title, policy) -> str:
    L = [f"# {title}", "",
         f"{summary['runs']} closed-loop runs of 90 s. Inputs searched: left calf strength {BOUNDS[0]}, wearer response gain "
         f"{BOUNDS[1]} (strength restored per correct vibration), reaction delay {BOUNDS[2]} s, seed.", ""]
    n_vib = summary["r2"].get("vibrations")
    each = ("each a single vibration in 90 s" if n_vib == summary["r2"]["vibrating_runs"]
            else f"{n_vib} vibrations in total")
    L += ["## R2: the healthy walker", "",
          f"{summary['r2']['runs']} healthy runs (seeds 100-119): {summary['r2']['vibrating_runs']} with a vibration "
          f"(R2 violated)" + (f", {each}" if summary["r2"]["vibrating_runs"] else "") +
          f". Lowest rho2 = {summary['r2']['rho2_min']:+.1f} points "
          "(negative = it vibrated); per-run values in falsification_r2.csv.", ""]
    for rho, lab, fmt in (("rho1", "R1 (never falls): robustness = lowest pelvis height - 0.7 m", "{:+.2f}"),
                          ("rho4", "R4 (settles within 10 points of the healthy walker from 60 s): robustness in points", "{:+.0f}")):
        L += [f"## Grid map, {lab}", "", "Rows: calf strength; columns: response gain; one table per reaction delay. "
              "Negative = requirement violated (counterexample).", ""]
        for d in G_DELAY:
            L += [f"Reaction delay {d:.2f} s", "", "| strength \\ gain | " + " | ".join(f"{g:.2f}" for g in G_GAIN) +
                  " | no feedback |", "|---" * (len(G_GAIN) + 2) + "|"]
            for st in G_STRENGTH:
                cells = [fmt.format(grid[(grid.strength == st) & (np.isclose(grid.gain, g)) & (np.isclose(grid.delay, d))][rho].iloc[0])
                         for g in G_GAIN]
                nf = nofb[nofb.strength == st][rho]
                L.append(f"| {st:.2f} | " + " | ".join(cells) + f" | {fmt.format(nf.iloc[0]) if len(nf) else '-'} |")
            L.append("")
    if len(ch):
        L += ["## Nelder-Mead refinement", "", "| chain | start (strength, gain, delay) | runs | lowest robustness | at (strength, gain, delay) |",
              "|---|---|---|---|---|"]
        for name, g in ch.groupby("chain", sort=False):
            rho = "rho1" if "rho1" in name else "rho4"
            s0, b = g.iloc[0], g.sort_values(rho).iloc[0]
            L.append(f"| {name} | {s0.strength:.3f}, {s0.gain:.3f}, {s0.delay:.2f} | {len(g)} | {b[rho]:+.3f} | "
                     f"{b.strength:.3f}, {b.gain:.3f}, {b.delay:.2f} |")
        L.append("")
    L += ["## Counterexamples, confirmed on seeds 11-15", "",
          "Most violated: the lowest robustness found. Mildest violation: the violating input with the highest calf",
          "strength (then the strongest, fastest response), i.e. the edge of where the system fails.", "",
          "| requirement | case | input (strength, gain, delay s) | robustness (seed 0) | with feedback: falls / R4 held | "
          "without feedback: falls / R4 held |", "|---|---|---|---|---|---|"]
    for rho, cases in summary["worst"].items():
        for case, w in cases.items():
            a = conf[(conf.requirement == rho) & (conf.case == case) & (conf.policy == policy)]
            b = conf[(conf.requirement == rho) & (conf.case == case) & (conf.policy == "none")]
            L.append(f"| {'R1' if rho == 'rho1' else 'R4'} | {case.replace('_', ' ')} | {w['strength']:.3f}, {w['gain']:.3f}, "
                     f"{w['delay']:.2f} | {w['rho']:+.3f} | {int(a.fell.sum())}/{len(a)} / {int((a.rho4 > 0).sum())}/{len(a)} | "
                     f"{int(b.fell.sum())}/{len(b)} / {int((b.rho4 > 0).sum())}/{len(b)} |")
    L += ["", f"R3 (never vibrates the weak foot): {summary['r3_violations']} violations in {summary['r3_runs']} runs with a weak calf "
          "and feedback (R3 does not apply to the healthy R2 runs).", ""]
    md = "\n".join(L)
    (pathlib.Path(out) / "falsification.md").write_text(md)
    return md
