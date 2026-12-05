"""Hardware evaluation: step detection on the generated trials, then the STL monitor on the real
recordings, replayed sample by sample, with the 3-fold split by trial number.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v1_single_threshold/hw_eval.py

Writes results/v1_single_threshold/hardware/: step_detection.json, folds.json, trials.csv, strides.csv,
thresholds_all.json (fit on all real trials; used for the simulator transfer check) and summary.md.

Split (decided up front): for fold k, the baseline and thresholds are fitted on trials != k of the
balanced conditions only (baseline: normal; thresholds: normal, fast, slow), and every condition's
trial k is replayed as the test. The generated trials are used only to score step timing: they
were built from the real condition averages, so fitting on them would leak the test trials.
"""

from __future__ import annotations

import json
import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from gaitmon.hardware import (BALANCED, CATEGORY, CONDITIONS, EXPECTED, detect_steps,  # noqa: E402
                              generated_trials, listening_params, read_trial, real_trials, replay)
from gaitmon.learn import fit_baseline, fit_thresholds, valid_values  # noqa: E402
from gaitmon.monitor import MonitorParams  # noqa: E402

OUT = ROOT / "results" / "v1_single_threshold" / "hardware"
HS_LABEL_OFFSET_MS = 59.0  # README: labels mark where the heel starts rising; a 3000 threshold fires ~59 ms later
MATCH_TOL_S = 0.15         # same tolerance as the dataset README's baseline
GAP, WINDOW, MARGIN = 4, 3, 0.25


# ------------------------------------------------------------------------------- step detection
def match(truth: np.ndarray, det: np.ndarray, tol: float):
    """Greedy one-to-one matching within +-tol. Returns (pairs, n_extra, n_missed)."""
    used, pairs = np.zeros(len(det), bool), []
    for i, t in enumerate(truth):
        if len(det) == 0:
            break
        d = np.abs(det - t)
        d[used] = np.inf
        j = int(np.argmin(d))
        if d[j] <= tol:
            used[j] = True
            pairs.append((i, j))
    return pairs, int((~used).sum()), len(truth) - len(pairs)


def stats_ms(x) -> dict:
    x = np.asarray(x, float) * 1000.0
    return dict(n=int(len(x)), mean=float(x.mean()), sd=float(x.std()), p5=float(np.percentile(x, 5)),
                p50=float(np.median(x)), p95=float(np.percentile(x, 95)))


def score_steps() -> dict:
    tot = {k: dict(found=0, extra=0, missed=0) for k in ("landing", "foot_lift")}
    err = {"landing": [], "foot_lift": [], "heel_lift_vs_toe_off": []}
    for g in generated_trials():
        ev = pd.read_csv(g["events"])
        steps = detect_steps(read_trial(g["path"]), flush=True)
        for side, f in (("left", "L"), ("right", "R")):
            e = ev[ev.foot == f]
            s = [x for x in steps if x.side == side]
            land = np.array([x.t_land for x in s])
            hs, to = e.heel_strike_ms.to_numpy() / 1000, e.toe_off_ms.to_numpy() / 1000
            pairs, a, b = match(hs, land, MATCH_TOL_S)
            tot["landing"]["found"] += len(pairs); tot["landing"]["extra"] += a; tot["landing"]["missed"] += b
            err["landing"] += [land[j] - hs[i] for i, j in pairs]
            err["heel_lift_vs_toe_off"] += [s[j].t_heel_lift - to[i] for i, j in pairs if s[j].t_heel_lift is not None]
            fl = np.array([x.t_foot_lift for x in s if x.t_foot_lift is not None])
            pairs, a, b = match(to, fl, MATCH_TOL_S)
            tot["foot_lift"]["found"] += len(pairs); tot["foot_lift"]["extra"] += a; tot["foot_lift"]["missed"] += b
            err["foot_lift"] += [fl[j] - to[i] for i, j in pairs]
    out = dict(trials=len(generated_trials()), tolerance_s=MATCH_TOL_S, hs_label_offset_ms=HS_LABEL_OFFSET_MS)
    for k in ("landing", "foot_lift"):
        n = tot[k]["found"] + tot[k]["missed"]
        out[k] = dict(tot[k], labelled=n, recall=tot[k]["found"] / n, error_ms=stats_ms(err[k]))
    lc = np.asarray(err["landing"]) - HS_LABEL_OFFSET_MS / 1000.0
    out["landing"]["error_ms_after_offset"] = stats_ms(lc)
    out["heel_lift_vs_toe_off_ms"] = stats_ms(err["heel_lift_vs_toe_off"])
    return out


# ------------------------------------------------------------------------------------ monitor
def strides_of(trace, name, fold, extra=None) -> list:
    rows = []
    for r in trace:
        row = dict(trial=name, fold=fold, **{k: r[k] for k in ("k", "t", "heel_l", "heel_r", "stance_l", "stance_r",
                                                                  "a", "stance_a", "warmup", "d", "rho_l", "rho_r", "vib", "level")})
        if extra:
            row.update(extra)
        rows.append(row)
    return rows


def verdict(rho_l, rho_r) -> str:
    if rho_l is not None and rho_l > 0:
        return "left"
    if rho_r is not None and rho_r > 0:
        return "right"
    return "none"


def cue_logic(verdicts, gap=GAP):
    """The monitor's state machine run on an arbitrary verdict sequence (used for the ML comparison)."""
    wait, out = 0, []
    for v in verdicts:
        if wait > 0:
            wait -= 1
            out.append("")
        elif v in ("left", "right"):
            out.append(v)
            wait = gap
        else:
            out.append("")
    return out


def window_features(trace, window=WINDOW):
    """Per stride with a full window: mean heel-down and stance asymmetry over the last `window` strides."""
    vals = [r for r in trace if not r["warmup"]]
    feats = []
    for i, r in enumerate(vals):
        w = vals[max(0, i - window + 1):i + 1]
        if len(w) < window:
            feats.append(None)
            continue
        st = [x["stance_a"] for x in w if x["stance_a"] is not None]
        feats.append([float(np.mean([x["a"] for x in w])), float(np.mean(st)) if st else 0.0])
    return vals, feats


def trial_result(name, cond, fold, vibs_l, vibs_r, first, n_strides, method) -> dict:
    exp = EXPECTED[cond]
    if exp is None:
        ok = vibs_l == 0 and vibs_r == 0
    else:
        ok = (vibs_l if exp == "left" else vibs_r) > 0 and (vibs_r if exp == "left" else vibs_l) == 0
    return dict(method=method, trial=name, condition=cond, category=CATEGORY[cond], fold=fold, expected=exp or "none",
                strides=n_strides, vib_left=vibs_l, vib_right=vibs_r, first_vib_stride=first, passed=bool(ok))


def evaluate(trials, rows, listen, symmetric: bool):
    folds, trial_rows, stride_rows = [], [], []
    for fold in (1, 2, 3):
        train = [r for r in trials if r["trial"] != fold]
        test = [r for r in trials if r["trial"] == fold]
        base = fit_baseline(valid_values(listen[r["name"]]) for r in train if r["condition"] == "normal")
        th = fit_thresholds([valid_values(listen[r["name"]]) for r in train if r["condition"] in BALANCED], base, WINDOW, MARGIN,
                            symmetric=symmetric)
        params = MonitorParams(baseline=base, c_left=th["c_left"], c_right=th["c_right"], window=WINDOW, gap=GAP)
        folds.append(dict(fold=fold, train=[r["name"] for r in train if r["condition"] in BALANCED], **{**th, **params.to_dict()}))

        # logistic-regression comparison: same folds, same window features, supervised on all train conditions
        from sklearn.linear_model import LogisticRegression  # noqa: PLC0415
        from sklearn.pipeline import make_pipeline  # noqa: PLC0415
        from sklearn.preprocessing import StandardScaler  # noqa: PLC0415
        X, y = [], []
        for r in train:
            _, f = window_features(listen[r["name"]])
            lab = EXPECTED[r["condition"]] or "none"
            X += [x for x in f if x is not None]
            y += [lab for x in f if x is not None]
        lr = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)).fit(X, y)

        for r in test:
            name, cond = r["name"], r["condition"]
            res = replay(rows[name], params)
            vibs = res["vibrations"]
            n_valid = len([x for x in res["trace"] if not x["warmup"]])
            first = vibs[0]["stride"] if vibs else None
            trial_rows.append(trial_result(name, cond, fold, sum(v["foot"] == "left" for v in vibs),
                                           sum(v["foot"] == "right" for v in vibs), first, n_valid, "stl"))
            vals, feats = window_features(res["trace"])
            pred = [lr.predict([f])[0] if f is not None else "none" for f in feats]
            lr_vibs = cue_logic(pred)
            lr_first = next((v["k"] for v, c in zip(vals, lr_vibs) if c), None)
            trial_rows.append(trial_result(name, cond, fold, lr_vibs.count("left"), lr_vibs.count("right"), lr_first,
                                           n_valid, "logistic_regression"))
            lab = EXPECTED[cond] or "none"
            pred_by_k = {v["k"]: (p, f is not None) for v, p, f in zip(vals, pred, feats)}
            for row in strides_of(res["trace"], name, fold, dict(condition=cond, category=CATEGORY[cond], label=lab)):
                p, full = pred_by_k.get(row["k"], ("none", False))
                row.update(stl_verdict=verdict(row["rho_l"], row["rho_r"]), lr_verdict=p, scored=bool(full))
                stride_rows.append(row)

    return folds, trial_rows, stride_rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print("scoring step detection on the generated trials ...", flush=True)
    steps = score_steps()
    (OUT / "step_detection.json").write_text(json.dumps(steps, indent=1))

    trials = real_trials()
    rows = {r["name"]: read_trial(r["path"]) for r in trials}
    listen = {r["name"]: replay(rows[r["name"]], listening_params(WINDOW))["trace"] for r in trials}
    step_counts = [dict(trial=r["name"], left=sum(s.side == "left" for s in detect_steps(rows[r["name"]])),
                        right=sum(s.side == "right" for s in detect_steps(rows[r["name"]])),
                        strides=len(valid_values(listen[r["name"]]))) for r in trials]

    folds, trial_rows, stride_rows = evaluate(trials, rows, listen, symmetric=True)
    folds2, trial_rows2, _ = evaluate(trials, rows, listen, symmetric=False)

    # final parameters fitted on every real trial (the hardware thresholds carried to the simulator)
    base_all = fit_baseline(valid_values(listen[r["name"]]) for r in trials if r["condition"] == "normal")
    th_all = fit_thresholds([valid_values(listen[r["name"]]) for r in trials if r["condition"] in BALANCED], base_all, WINDOW, MARGIN,
                            symmetric=True)
    all_params = MonitorParams(baseline=base_all, c_left=th_all["c_left"], c_right=th_all["c_right"], window=WINDOW, gap=GAP)
    (OUT / "thresholds_all.json").write_text(json.dumps({**th_all, **all_params.to_dict()}, indent=1))

    tr, st = pd.DataFrame(trial_rows), pd.DataFrame(stride_rows)
    tr.to_csv(OUT / "trials.csv", index=False)
    st.round(5).to_csv(OUT / "strides.csv", index=False)
    pd.DataFrame(step_counts).to_csv(OUT / "step_counts_real.csv", index=False)
    (OUT / "folds.json").write_text(json.dumps(folds, indent=1))
    tr2 = pd.DataFrame(trial_rows2)
    tr2.to_csv(OUT / "trials_two_sided.csv", index=False)
    (OUT / "folds_two_sided.json").write_text(json.dumps(folds2, indent=1))
    write_summary(steps, folds, tr, st, all_params, th_all, folds2, tr2)
    print((OUT / "summary.md").read_text())


def pct(x) -> str:
    return f"{100 * x:.0f} %"


def write_summary(steps, folds, tr, st, all_params, th_all, folds2, tr2):
    L = ["# Hardware results: STL monitor on the insole recordings", ""]
    L += ["Real recordings replayed sample by sample (no look-ahead). 3 folds by trial number: fit on trials",
          "1-2 / 1-3 / 2-3 of the balanced conditions, test on the remaining trial of every condition.", ""]
    L += ["## Step detection (generated trials, exact labels)", "",
          "| event | labelled | found | missed | extra | timing error mean +- sd (ms) |", "|---|---|---|---|---|---|"]
    for k, lab in (("landing", "landing (heel strike)"), ("foot_lift", "foot lift (toe-off)")):
        s = steps[k]
        e = s["error_ms_after_offset"] if k == "landing" else s["error_ms"]
        L.append(f"| {lab} | {s['labelled']} | {s['found']} ({pct(s['recall'])}) | {s['missed']} | {s['extra']} | "
                 f"{e['mean']:+.1f} +- {e['sd']:.1f} |")
    L += ["", f"Matched within +-{int(MATCH_TOL_S * 1000)} ms. Landing error is after subtracting the {HS_LABEL_OFFSET_MS:.0f} ms "
          "definition offset (labels mark where the heel starts rising). Heel lift vs labelled toe-off: "
          f"{steps['heel_lift_vs_toe_off_ms']['mean']:+.1f} +- {steps['heel_lift_vs_toe_off_ms']['sd']:.1f} ms.", ""]
    L += ["## Learned parameters per fold", "", "| fold | baseline | c_left | c_right | tightest left / right | windows |",
          "|---|---|---|---|---|---|"]
    for f in folds:
        L.append(f"| {f['fold']} | {f['baseline']:+.1f} | {f['c_left']:.1f} | {f['c_right']:.1f} | "
                 f"{f['tight_left']:.1f} / {f['tight_right']:.1f} | {f['n_windows']} |")
    L.append(f"| all trials | {all_params.baseline:+.1f} | {all_params.c_left:.1f} | {all_params.c_right:.1f} | "
             f"{th_all['tight_left']:.1f} / {th_all['tight_right']:.1f} | {th_all['n_windows']} |")
    L += ["", "Thresholds are in points of heel-down asymmetry, 100 (L - R) / mean(L, R), around the baseline, "
          "and include the 25 % margin fixed in advance. One threshold serves both feet (see the last section).", ""]
    L += ["## Per trial (main result)", "",
          "Pass: balanced walking gets no vibration; an imbalanced trial gets at least one vibration on the "
          "overloaded foot and none on the other.", "",
          "| condition | expected | STL monitor: passed | vibrations L / R per trial | first vibration (stride) | logistic regression: passed |",
          "|---|---|---|---|---|---|"]
    for c in CONDITIONS:
        g, m = tr[(tr.condition == c) & (tr.method == "stl")].sort_values("fold"), tr[(tr.condition == c) & (tr.method != "stl")]
        vib = ", ".join(f"{a}/{b}" for a, b in zip(g.vib_left, g.vib_right))
        first = ", ".join("-" if pd.isna(x) else str(int(x)) for x in g.first_vib_stride)
        L.append(f"| {c} | {EXPECTED[c] or 'none'} | {int(g.passed.sum())}/{len(g)} | {vib} | {first} | {int(m.passed.sum())}/{len(m)} |")
    L += [""]
    L += ["| category | trials | STL monitor passed | logistic regression passed |", "|---|---|---|---|"]
    for cat, lab in (("balanced", "balanced (normal, fast, slow)"), ("longer", "longer stance (main)"), ("heavy", "carried weight (hard)")):
        a, b = tr[(tr.category == cat) & (tr.method == "stl")], tr[(tr.category == cat) & (tr.method != "stl")]
        L.append(f"| {lab} | {len(a)} | {int(a.passed.sum())}/{len(a)} | {int(b.passed.sum())}/{len(b)} |")
    main = tr[tr.category != "heavy"]
    L.append(f"| **main result (balanced + longer)** | {len(main) // 2} | {int(main[main.method == 'stl'].passed.sum())}/{len(main) // 2} | "
             f"{int(main[main.method != 'stl'].passed.sum())}/{len(main) // 2} |")
    L += ["", "## Per stride (strides with a full 3-stride window)", "",
          "| category | strides | STL verdict correct | logistic regression correct |", "|---|---|---|---|"]
    sc = st[st.scored]
    for cat in ("balanced", "longer", "heavy"):
        g = sc[sc.category == cat]
        L.append(f"| {cat} | {len(g)} | {pct((g.stl_verdict == g.label).mean())} | {pct((g.lr_verdict == g.label).mean())} |")
    for c in ("left_heavy", "right_heavy"):
        g = sc[sc.condition == c]
        L.append(f"| {c} | {len(g)} | {pct((g.stl_verdict == g.label).mean())} | {pct((g.lr_verdict == g.label).mean())} |")
    L += ["", "The logistic regression is supervised on every training condition, heavy and longer included, so it",
          "sees labelled imbalance the STL monitor never sees. It is a comparison only and is not part of the system.",
          "Its per-trial result uses the same cue state machine (4-stride wait) on its per-stride verdicts.", ""]
    L += ["## Why one threshold for both feet", "",
          "Fitting c_left and c_right separately (the first plan) leaves the right side unconstrained: the balanced",
          "training trials lean positive (fast and slow sit above the normal baseline), so almost no 3-stride window",
          "lies entirely below the baseline and the tightest c_right collapses to about 0. This is visible from the",
          "training data alone. With one threshold, 'balanced' means |d| <= c, mined the same way.", "",
          "| fold | two-sided c_left | two-sided c_right |", "|---|---|---|"]
    L += [f"| {f['fold']} | {f['c_left']:.1f} | {f['c_right']:.1f} |" for f in folds2]
    L += ["", "| category | trials | one threshold (default) passed | two-sided passed |", "|---|---|---|---|"]
    for cat in ("balanced", "longer", "heavy"):
        a, b = tr[(tr.category == cat) & (tr.method == "stl")], tr2[(tr2.category == cat) & (tr2.method == "stl")]
        L.append(f"| {cat} | {len(a)} | {int(a.passed.sum())}/{len(a)} | {int(b.passed.sum())}/{len(b)} |")
    L += [""]
    (OUT / "summary.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
