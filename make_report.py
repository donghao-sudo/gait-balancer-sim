"""Aggregate outputs_kinesis/ into metrics.json, summary.md and comparison figures.

  .venv/bin/python make_report.py
"""

from __future__ import annotations

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from gaitsim.evaluate import score_events, summarize  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "outputs_kinesis"  # --out overrides
WINDOW = 5
ORDER = ["healthy", "open_loop", "closed_loop", "sudden"]
TITLE = {"healthy": "healthy control (feedback on)", "open_loop": "left calf at 0.5, no feedback",
         "closed_loop": "left calf at 0.5, closed-loop feedback", "sudden": "sudden drop to 0.5 at t = 20 s, closed loop"}
C = dict(left="tab:blue", right="tab:red")


def load():
    runs = []
    for name in ORDER:
        for d in sorted((OUT / name).glob("seed*")):
            if not (d / "summary.json").exists():
                continue
            r = dict(dir=d, s=json.loads((d / "summary.json").read_text()))
            for k in ("ground_truth", "detected_events", "strides", "cues", "timeline", "fsr"):
                r[k] = pd.read_csv(d / f"{k}.csv")
            runs.append(r)
    return runs


def pooled_detection(runs, tol):
    tot = {ev: dict(tp=0, fp=0, fn=0, err=[], lat=[]) for ev in ("HS", "TO")}
    for r in runs:
        sc = score_events(r["ground_truth"], r["detected_events"], 1.0, r["s"]["seconds"] - 0.2, tol)
        for ev in sc:
            for k in ("tp", "fp", "fn"):
                tot[ev][k] += sc[ev][k]
            tot[ev]["err"] += sc[ev]["errors"]
            tot[ev]["lat"] += sc[ev]["decision_latency"]
    out = {}
    for ev, t in tot.items():
        p, rc = t["tp"] / max(t["tp"] + t["fp"], 1), t["tp"] / max(t["tp"] + t["fn"], 1)
        out[ev] = dict(tp=t["tp"], fp=t["fp"], fn=t["fn"], precision=p, recall=rc, f1=2 * p * rc / max(p + rc, 1e-12),
                       timing_error_ms=summarize(t["err"]), decision_latency_ms=summarize(t["lat"]), _err=t["err"], _lat=t["lat"])
    return out


def fig_scenarios(runs, cal, thr, seed=0):
    sel = [r for r in runs if r["s"]["seed"] == seed]
    fig, axs = plt.subplots(len(sel), 1, figsize=(11, 2.6 * len(sel)), sharex=True)
    for ax, r in zip(np.atleast_1d(axs), sel):
        st, tl = r["strides"], r["timeline"]
        ax.axhspan(cal - thr, cal + thr, color="tab:green", alpha=0.15, lw=0, label="reference ± threshold")
        ax.plot(st.time, st.si, ".", color="0.6", ms=4, label="stride SI")
        m = st.si_mean.notna()
        ax.plot(st.time[m], st.si_mean[m], "-o", color="tab:blue", ms=3, lw=1.2, label=f"{WINDOW}-stride mean")
        for i, t in enumerate(r["cues"].time):
            ax.axvline(t, color="tab:red", lw=1, label="cue" if i == 0 else None)
        ax.set_ylim(cal - 60, cal + 60)
        ax.set_ylabel("load-impulse SI (%)")
        ax2 = ax.twinx()
        ax2.plot(tl.Time, tl.left_calf_strength, color="tab:orange", lw=1.5)
        ax2.set_ylim(0.3, 1.1)
        ax2.set_ylabel("left calf strength", color="tab:orange")
        note = "cues logged but not delivered" if not r["s"]["feedback"] else f"{r['s']['n_cues']} cues"
        ax.set_title(f"{TITLE[r['s']['scenario']]}  (seed {seed}; {note})", fontsize=10, loc="left")
    np.atleast_1d(axs)[0].legend(loc="upper right", ncol=4, fontsize=8)
    np.atleast_1d(axs)[-1].set_xlabel("time (s)")
    fig.tight_layout()
    fig.savefig(OUT / "fig_scenarios.png", dpi=110)
    plt.close(fig)


def fig_recovery(runs, cal, thr):
    fig, axs = plt.subplots(1, 3, figsize=(14, 3.6), sharey=True)
    for ax, name in zip(axs, ["open_loop", "closed_loop", "sudden"]):
        ax.axhspan(cal - thr, cal + thr, color="tab:green", alpha=0.15, lw=0)
        for r in [r for r in runs if r["s"]["scenario"] == name]:
            st = r["strides"]
            ax.plot(st.time, st.si.rolling(WINDOW, min_periods=WINDOW).mean(), lw=1, label=f"seed {r['s']['seed']}")
        ax.set_title(TITLE[name], fontsize=10)
        ax.set_xlabel("time (s)")
    axs[0].set_ylabel(f"load-impulse SI, {WINDOW}-stride rolling mean (%)")
    axs[0].legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "fig_recovery.png", dpi=110)
    plt.close(fig)


def fig_detection(det):
    fig, axs = plt.subplots(1, 3, figsize=(14, 3.6))
    d = det["0.1"]
    for ax, ev, name in ((axs[0], "HS", "initial contact (HS)"), (axs[1], "TO", "foot off (TO)")):
        e = np.array(d[ev]["_err"]) * 1e3
        ax.hist(e, bins=np.arange(-20, 81, 5), color="tab:blue")
        ax.axvline(0, color="k", lw=0.8)
        ax.set_title(f"{name}: detected − truth, n = {len(e)}\nmean {e.mean():+.1f} ms, sd {e.std():.1f} ms", fontsize=10)
        ax.set_xlabel("timing error (ms)")
    tols = sorted(det, key=float)
    x = np.arange(len(tols))
    axs[2].bar(x - 0.2, [det[t]["HS"]["f1"] for t in tols], 0.4, label="HS")
    axs[2].bar(x + 0.2, [det[t]["TO"]["f1"] for t in tols], 0.4, label="TO")
    axs[2].set_xticks(x, [f"±{float(t) * 1e3:.0f} ms" for t in tols])
    axs[2].set_ylim(0, 1.05)
    axs[2].set_title("F1 vs matching tolerance (all runs pooled)", fontsize=10)
    axs[2].legend()
    fig.tight_layout()
    fig.savefig(OUT / "fig_detection.png", dpi=110)
    plt.close(fig)


def fig_signals(run, t0=10.0, t1=13.0):
    f, tr, de = run["fsr"], run["ground_truth"], run["detected_events"]
    f = f[f.Time.between(t0, t1)]
    fig, axs = plt.subplots(2, 1, figsize=(12, 5), sharex=True)
    for ax, side in zip(axs, ("left", "right")):
        ax.plot(f.Time, f[f"{side}_forefoot"], color=C[side], lw=1, label=f"{side}_forefoot")
        ax.plot(f.Time, f[f"{side}_heel"], color="0.5", lw=1, label=f"{side}_heel")
        for src, ls, lab in ((tr, "-", "truth"), (de, "--", "detected")):
            e = src[(src.side == side) & src.Time.between(t0, t1)]
            for ev, col in (("HS", "tab:green"), ("TO", "tab:purple")):
                for i, t in enumerate(e[e.event == ev].Time):
                    ax.axvline(t, color=col, ls=ls, lw=1.2, label=f"{ev} {lab}" if i == 0 else None)
        ax.set_ylabel("force (N)")
        ax.legend(loc="upper right", ncol=6, fontsize=7)
    axs[-1].set_xlabel("time (s)")
    fig.suptitle("100 Hz FSR channels with ground-truth (solid) and detected (dashed) events", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "fig_signals.png", dpi=110)
    plt.close(fig)


def main():
    import argparse

    global OUT, WINDOW
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="outputs_kinesis")
    OUT = ROOT / ap.parse_args().out
    runs = load()
    cal = json.loads((OUT / "calibration.json").read_text())
    cfg = json.loads((OUT / "config.json").read_text()) if (OUT / "config.json").exists() else dict(balance=dict(threshold=12.0, window=5))
    thr, WINDOW = float(cfg["balance"]["threshold"]), int(cfg["balance"]["window"])
    det = {str(tol): pooled_detection(runs, tol) for tol in (0.03, 0.05, 0.1)}
    comp = np.concatenate([r["timeline"].compute_ms.to_numpy() for r in runs])
    cue_lat = [x for r in runs for x in [r["s"]["cue_latency_after_toe_off_ms"]] if x.get("n")]
    rows = []
    for name in ORDER:
        rs = [r["s"] for r in runs if r["s"]["scenario"] == name]
        if not rs:
            continue
        fc = [s["first_cue_after_onset_s"] for s in rs if s["first_cue_after_onset_s"] is not None]
        rows.append(dict(
            scenario=name, runs=len(rs), falls=sum(s["fallen"] for s in rs),
            cues_per_run=[s["n_cues"] for s in rs],
            first_cue_after_onset_s=[round(x, 1) for x in fc],
            final_strength=[round(s["final_strength"], 2) for s in rs],
            si_first_10s=float(np.mean([s["si_first_10s_after_onset"] for s in rs])),
            si_last_15s=float(np.mean([s["si_last_15s"] for s in rs])),
            si_last_15s_per_seed=[round(s["si_last_15s"], 1) for s in rs],
            f1_hs=float(np.mean([s["events"]["HS"]["f1"] for s in rs])), f1_to=float(np.mean([s["events"]["TO"]["f1"] for s in rs])),
            cue_actions=sorted({a for s in rs for a in s["cue_actions"]}),
        ))
    metrics = dict(
        reference_si=cal["ref_si"], calibration_stride_sd=cal["stride_sd"], threshold=thr, scenarios=rows,
        detection={tol: {ev: {k: v for k, v in d[ev].items() if not k.startswith("_")} for ev in d} for tol, d in det.items()},
        compute_ms_per_frame=summarize(comp, scale=1.0),
        cue_latency_after_toe_off_ms=dict(mean=float(np.mean([c["mean"] for c in cue_lat])), max=float(np.max([c["max"] for c in cue_lat]))) if cue_lat else {},
    )
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=1))
    fig_scenarios(runs, cal["ref_si"], thr)
    fig_recovery(runs, cal["ref_si"], thr)
    fig_detection(det)
    sig = [r for r in runs if r["s"]["scenario"] == "closed_loop" and r["s"]["seed"] == 0]
    if sig:
        fig_signals(sig[0])

    L = ["# Gait simulation: detection and closed-loop balance feedback", "",
         f"Reference symmetry index of this walker (calibration seeds): {cal['ref_si']:+.1f} % (single-stride sd {cal['stride_sd']:.1f}). "
         f"Cue when the {WINDOW}-stride mean deviates by more than {thr:.0f} points.", "",
         "## Event detection vs simulator ground truth (all runs pooled)", "",
         "| tolerance | event | TP | FP | FN | precision | recall | F1 |", "|---|---|---|---|---|---|---|---|"]
    for tol in sorted(det, key=float):
        for ev in ("HS", "TO"):
            d = det[tol][ev]
            L.append(f"| ±{float(tol) * 1e3:.0f} ms | {ev} | {d['tp']} | {d['fp']} | {d['fn']} | {d['precision']:.3f} | {d['recall']:.3f} | {d['f1']:.3f} |")
    d = det["0.1"]
    L += ["", "## Timing and latency", "", "| quantity | mean | sd | MAE | p95 | max |", "|---|---|---|---|---|---|"]
    for lab, x in (("HS timestamp error (ms)", d["HS"]["timing_error_ms"]), ("TO timestamp error (ms)", d["TO"]["timing_error_ms"]),
                   ("HS decision latency (ms)", d["HS"]["decision_latency_ms"]), ("TO decision latency (ms)", d["TO"]["decision_latency_ms"])):
        L.append(f"| {lab} | {x['mean']:+.1f} | {x['sd']:.1f} | {x['mae']:.1f} | {x['p95']:.1f} | {x['max']:.1f} |")
    c = metrics["compute_ms_per_frame"]
    L.append(f"| compute time per 10 ms frame (ms) | {c['mean']:.4f} | {c['sd']:.4f} | - | {c['p95']:.4f} | {c['max']:.4f} |")
    if cue_lat:
        L.append(f"| cue after the toe-off that completed the evidence (ms) | {metrics['cue_latency_after_toe_off_ms']['mean']:.0f} | - | - | - | {metrics['cue_latency_after_toe_off_ms']['max']:.0f} |")
    L += ["", "## Scenarios", "", "| scenario | runs | falls | cues per run | first cue after onset (s) | final left calf strength | SI first 10 s | SI last 15 s |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['scenario']} | {r['runs']} | {r['falls']} | {r['cues_per_run']} | {r['first_cue_after_onset_s'] or '-'} | {r['final_strength']} | {r['si_first_10s']:+.1f} | {r['si_last_15s']:+.1f} |")
    (OUT / "summary.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
