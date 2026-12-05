"""rtamt re-check of every version 2 (hysteresis) trace: start/stop robustness, the episode state
(not phi_off) since phi_on, properties P1-P6, and requirements R1/R4 of every simulator run.

    third_party/rtamt-venv/bin/python stl_monitor/experiments/v2_hysteresis/run_checks.py

Reads results/v2_hysteresis/hardware/strides.csv + folds.json and every version 2 run in
results/v2_hysteresis/sim/runs/ (kept locally, not in git). Writes results/v2_hysteresis/checks.{json,md,csv}.
"""

from __future__ import annotations

import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from gaitmon.checks import check_hysteresis_trace, check_r1, check_r4  # noqa: E402

OUT = ROOT / "results" / "v2_hysteresis"
PROPS = ("P1", "P2", "P3", "P4", "P5", "P6")
NAMES = {"P1": "P1 no chattering (no vibration within 4 strides of another)",
         "P2": "P2 vibrates a foot only during that foot's episode",
         "P3": "P3 during an episode, once the wait is over and below the cap, it vibrates",
         "P4": "P4 never both feet",
         "P5": "P5 never vibrates a foot whose stop formula holds",
         "P6": "P6 at most 10 vibrations per episode"}


def nn(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


def trace_check(t: pd.DataFrame, p: dict) -> dict:
    t = t[~t.warmup].sort_values("k")
    return check_hysteresis_trace(t.d.tolist(), t.vib.fillna("").tolist(), t.active.fillna("").tolist(),
                                  [nn(x) for x in t.rho_l], [nn(x) for x in t.rho_r], [nn(x) for x in t.rho_off_l],
                                  [nn(x) for x in t.rho_off_r], p["c_left"], p["c_right"], p["c_off"], p["window"],
                                  p["off_window"], p["gap"], p["max_cues"])


def main():
    rows = []
    st = pd.read_csv(OUT / "hardware" / "strides.csv")
    folds = {f["fold"]: f for f in json.loads((OUT / "hardware" / "folds.json").read_text())}
    for (trial, fold), g in st.groupby(["trial", "fold"], sort=False):
        rows.append(dict(source="hardware", run=f"{trial}_fold{fold}", **trace_check(g, folds[fold])))
    print(f"hardware traces checked: {len(rows)}", flush=True)
    for rj in sorted((OUT / "sim" / "runs").rglob("run.json")):
        d, run = rj.parent, json.loads(rj.read_text())
        row = dict(source="simulator", run=str(d.relative_to(OUT / "sim" / "runs")), policy=run["policy"])
        row["R1_rtamt"], row["R1_run"] = check_r1(pd.read_csv(d / "pelvis.csv").pelvis_z.tolist()), run["rho1"]
        late = pd.read_csv(d / "r4_signal.csv")
        late = late[late.t >= 60.0].rolling_load_asymmetry.tolist()
        row["R4_rtamt"] = check_r4(late, run["healthy"]) if not run["fell"] and late else -10.0
        row["R4_run"] = run["rho4"]
        if run["policy"] == "hyst" and (d / "monitor_trace.csv").exists():
            row.update(trace_check(pd.read_csv(d / "monitor_trace.csv"), run["params"]))
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "checks.csv", index=False)
    mon = df[df.P1.notna()]
    sim = df[df.source == "simulator"]
    summary = dict(traces=int(len(mon)), hardware_traces=int((mon.source == "hardware").sum()),
                   simulator_traces=int((mon.source == "simulator").sum()), strides=int(mon.strides.sum()),
                   too_short=int(df.get("too_short", pd.Series(dtype=bool)).fillna(False).sum()),
                   robustness_compared=int(mon.robustness_compared.sum()), robustness_max_abs_diff=float(mon.robustness_max_abs_diff.max()),
                   episode_state_mismatches=int(mon.episode_state_mismatches.sum()), episodes=int(mon.episodes.sum()),
                   properties={p: dict(held=int((mon[p] > 0).sum()), violated=int((mon[p] <= 0).sum())) for p in PROPS},
                   sim_runs=int(len(sim)), R1_max_abs_diff=float((sim.R1_rtamt - sim.R1_run).abs().max()),
                   R4_max_abs_diff=float((sim.R4_rtamt - sim.R4_run).abs().max()))
    (OUT / "checks.json").write_text(json.dumps(summary, indent=1))
    L = ["# Version 2 (hysteresis): rtamt cross-checks", "",
         f"{summary['traces']} monitor traces ({summary['hardware_traces']} hardware replays, {summary['simulator_traces']} closed-loop "
         f"simulator runs; {summary['strides']} strides, {summary['episodes']} episodes) re-evaluated with rtamt. "
         f"{summary['too_short']} runs that fell before one 3-stride window have nothing to check.", "",
         "| check | result |", "|---|---|",
         f"| start / stop robustness, rtamt vs monitor | {summary['robustness_compared']} values, largest difference "
         f"{summary['robustness_max_abs_diff']:.1e} (CSV rounding) |",
         f"| episode state (not phi_off) since phi_on, rtamt vs monitor | {summary['episode_state_mismatches']} mismatching strides |"]
    L += [f"| {NAMES[p]} | held on {summary['properties'][p]['held']} / {summary['traces']} traces |" for p in PROPS]
    L += [f"| R1 robustness, rtamt vs run log ({summary['sim_runs']} simulator runs) | largest difference {summary['R1_max_abs_diff']:.1e} m |",
          f"| R4 robustness, rtamt vs run log | largest difference {summary['R4_max_abs_diff']:.1e} points |", ""]
    (OUT / "checks.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
