"""Re-check every logged trace with rtamt: the monitor's STL robustness, its LTL properties P1-P4, and
the requirements R1 and R4 of every simulator run.

    ./setup_checks.sh                                   # once
    third_party/rtamt-venv/bin/python stl_monitor/experiments/v1_single_threshold/run_checks.py

Reads results/v1_single_threshold/hardware/strides.csv + folds.json and every run in results/v1_single_threshold/sim/runs/ that has a
run.json (simulator runs are kept locally; they are not in git). Writes results/v1_single_threshold/checks.json and
results/v1_single_threshold/checks.md.
"""

from __future__ import annotations

import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from gaitmon.checks import check_r1, check_r4, check_stride_trace  # noqa: E402

OUT = ROOT / "results" / "v1_single_threshold"
PROPS = ("P1", "P2", "P3", "P4")


def nn(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


def hardware() -> list:
    st = pd.read_csv(OUT / "hardware" / "strides.csv")
    folds = {f["fold"]: f for f in json.loads((OUT / "hardware" / "folds.json").read_text())}
    rows = []
    for (trial, fold), g in st[~st.warmup].groupby(["trial", "fold"], sort=False):
        g = g.sort_values("k")
        f = folds[fold]
        r = check_stride_trace(g.d.tolist(), g.vib.fillna("").tolist(), [nn(x) for x in g.rho_l], [nn(x) for x in g.rho_r],
                               f["c_left"], f["c_right"], f["window"], f["gap"])
        rows.append(dict(source="hardware", group="system", run=f"{trial}_fold{fold}", **r))
    return rows


def run_settings(run: dict, rel: str, cal: dict):
    """(monitor params, R4 centre, group) a simulator run was made with. Newer runs record both in
    run.json; for older ones they follow from the experiment (folder name)."""
    params = run.get("params")
    if params is None:
        params = dict(cal["hardware_transfer"] if "stl_hardware_c" in rel else cal["monitor"])
        name = rel.split("/")[-1]
        if rel.startswith("tradeoffs/gap"):
            params["gap"] = int(name.split("_")[0][3:])
        elif rel.startswith("tradeoffs/c"):  # folder names round c to 2 decimals: snap to the exact values used
            tight = max(cal["thresholds"]["tight_left"], cal["thresholds"]["tight_right"])
            exact = [cal["monitor"]["c_left"], tight, 0.75 * tight, 0.5 * tight]
            c = float(name.split("_")[0][1:])
            params["c_left"] = params["c_right"] = min(exact, key=lambda x: abs(x - c))
    healthy = run.get("healthy", 0.0 if rel.startswith("calibration") else cal["healthy_load_asymmetry"])
    group = "what-if" if rel.startswith("tradeoffs") else ("calibration" if rel.startswith("calibration") else "system")
    return params, healthy, group


def simulator() -> list:
    cal = json.loads((OUT / "sim" / "calibration.json").read_text())
    rows = []
    for rj in sorted((OUT / "sim" / "runs").rglob("run.json")):
        d = rj.parent
        run = json.loads(rj.read_text())
        rel = str(d.relative_to(OUT / "sim" / "runs"))
        p, healthy, group = run_settings(run, rel, cal)
        row = dict(source="simulator", group=group, run=rel)
        z = pd.read_csv(d / "pelvis.csv").pelvis_z.tolist()
        row["R1_rtamt"], row["R1_run"] = check_r1(z), run["rho1"]
        sig = pd.read_csv(d / "r4_signal.csv")
        late = sig[sig.t >= 60.0].rolling_load_asymmetry.tolist()
        row["R4_rtamt"] = check_r4(late, healthy) if not run["fell"] and late else -10.0
        row["R4_run"] = run["rho4"]
        tr = d / "monitor_trace.csv"
        if tr.exists() and run["policy"] == "stl":
            t = pd.read_csv(tr)
            t = t[~t.warmup]
            row.update(check_stride_trace(t.d.tolist(), t.vib.fillna("").tolist(), [nn(x) for x in t.rho_l],
                                          [nn(x) for x in t.rho_r], p["c_left"], p["c_right"], p["window"], p["gap"]))
        rows.append(row)
    return rows


def main():
    rows = hardware()
    print(f"hardware traces checked: {len(rows)}", flush=True)
    rows += simulator()
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "checks.csv", index=False)
    mon = df[df.P1.notna() & (df.group == "system")]
    whatif = df[df.P1.notna() & (df.group == "what-if")]
    short = int((df.get("too_short", pd.Series(dtype=bool)) == True).sum())  # noqa: E712
    sim = df[df.source == "simulator"]
    summary = dict(
        traces=int(len(mon)), strides=int(mon.strides.sum()),
        hardware_traces=int((mon.source == "hardware").sum()), simulator_traces=int((mon.source == "simulator").sum()),
        phi_compared=int(df.phi_compared.fillna(0).sum()), phi_max_abs_diff=float(df.phi_max_abs_diff.max()),
        properties={p: dict(held=int((mon[p] > 0).sum()), violated=int((mon[p] <= 0).sum())) for p in PROPS},
        too_short=short,
        whatif_traces=int(len(whatif)),
        whatif_properties={p: dict(held=int((whatif[p] > 0).sum()), violated=int((whatif[p] <= 0).sum())) for p in PROPS},
        sim_runs=int(len(sim)),
        R1_max_abs_diff=float((sim.R1_rtamt - sim.R1_run).abs().max()) if len(sim) else None,
        R4_max_abs_diff=float((sim.R4_rtamt - sim.R4_run).abs().max()) if len(sim) else None,
    )
    (OUT / "checks.json").write_text(json.dumps(summary, indent=1))
    L = ["# rtamt cross-checks", "",
         f"{summary['traces']} monitor traces of the system ({summary['hardware_traces']} hardware replays, "
         f"{summary['simulator_traces']} closed-loop simulator runs; {summary['strides']} strides) re-evaluated with rtamt "
         "(course pin, discrete-time STL), each against the thresholds and wait it ran with. "
         f"{summary['too_short']} runs that fell before completing one 3-stride window have nothing to check.", "",
         "| check | result |", "|---|---|",
         f"| phi_L / phi_R robustness, rtamt vs hand-written monitor | {summary['phi_compared']} values compared, largest difference "
         f"{summary['phi_max_abs_diff']:.1e} points (CSV rounding) |"]
    names = {"P1": "P1 no chattering (no vibration within the wait of another)", "P2": "P2 justified (vibrates a foot only while its formula holds)",
             "P3": "P3 responsive (formula holds and the wait is over -> vibrates)", "P4": "P4 never both feet"}
    for p in PROPS:
        L.append(f"| {names[p]} | held on {summary['properties'][p]['held']} / {summary['traces']} traces |")
    if summary["whatif_traces"]:
        L.append(f"| P1-P4 on the what-if runs (other waits and thresholds), against their own settings | held on "
                 f"{min(v['held'] for v in summary['whatif_properties'].values())} / {summary['whatif_traces']} traces |")
    if len(sim):
        L.append(f"| R1 robustness, rtamt vs run log ({summary['sim_runs']} simulator runs) | largest difference {summary['R1_max_abs_diff']:.1e} m |")
        L.append(f"| R4 robustness, rtamt vs run log | largest difference {summary['R4_max_abs_diff']:.1e} points |")
    L.append("")
    (OUT / "checks.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
