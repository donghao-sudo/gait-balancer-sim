"""Version 2 (hysteresis) on the insole recordings, replayed live, compared with version 1.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v2_hysteresis/hw_eval.py

Same 3-fold split by trial number as version 1, same start threshold per fold (learned from the
balanced walking of the other two trials). The recordings have no closed loop, so the stop threshold
cannot be tuned on them; it is carried over from the simulator as a fraction of the start threshold:
c_off = kappa * c_on with kappa from results/v2_hysteresis/sim/calibration.json.

What changes on recordings: once an episode starts, version 2 keeps vibrating every 5 strides until
2 strides are back below c_off, where version 1 needs 3 strides beyond c every time. A recording has
no wearer who responds, so the pass/fail rules are those of version 1 (balanced: no vibration;
imbalanced: the overloaded foot, never the other).
Writes results/v2_hysteresis/hardware/: folds.json, trials.csv, strides.csv, summary.md.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from gaitmon.hardware import BALANCED, CATEGORY, CONDITIONS, EXPECTED, listening_params, read_trial, real_trials, replay  # noqa: E402
from gaitmon.hysteresis import HysteresisMonitor, HysteresisParams  # noqa: E402
from gaitmon.learn import fit_baseline, fit_thresholds, valid_values  # noqa: E402

OUT = ROOT / "results" / "v2_hysteresis" / "hardware"
V1 = ROOT / "results" / "v1_single_threshold" / "hardware"
CAL = ROOT / "results" / "v2_hysteresis" / "sim" / "calibration.json"
WINDOW, MARGIN = 3, 0.25


def passed(cond, vl, vr) -> bool:
    exp = EXPECTED[cond]
    if exp is None:
        return vl == 0 and vr == 0
    return (vl if exp == "left" else vr) > 0 and (vr if exp == "left" else vl) == 0


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cal = json.loads(CAL.read_text())
    kappa, max_cues = cal["kappa"], cal["monitor"]["max_cues"]
    trials = real_trials()
    rows = {r["name"]: read_trial(r["path"]) for r in trials}
    listen = {r["name"]: replay(rows[r["name"]], listening_params(WINDOW))["trace"] for r in trials}
    folds, trial_rows, stride_rows = [], [], []
    for fold in (1, 2, 3):
        train = [r for r in trials if r["trial"] != fold]
        base = fit_baseline(valid_values(listen[r["name"]]) for r in train if r["condition"] == "normal")
        th = fit_thresholds([valid_values(listen[r["name"]]) for r in train if r["condition"] in BALANCED], base, WINDOW, MARGIN)
        p = HysteresisParams(baseline=base, c_left=th["c_left"], c_right=th["c_right"], c_off=kappa * th["c_left"], max_cues=max_cues)
        folds.append(dict(fold=fold, **p.to_dict(), kappa=kappa))
        for r in (r for r in trials if r["trial"] == fold):
            name, cond = r["name"], r["condition"]
            res = replay(rows[name], p, monitor_cls=HysteresisMonitor)
            vibs, tr = res["vibrations"], res["trace"]
            vl, vr = sum(v["foot"] == "left" for v in vibs), sum(v["foot"] == "right" for v in vibs)
            trial_rows.append(dict(trial=name, condition=cond, category=CATEGORY[cond], fold=fold, expected=EXPECTED[cond] or "none",
                                   strides=len([x for x in tr if not x["warmup"]]), vib_left=vl, vib_right=vr,
                                   episodes=len({x["episode"] for x in tr if x["episode"]}),
                                   first_vib_stride=vibs[0]["stride"] if vibs else None, passed=passed(cond, vl, vr)))
            lab = EXPECTED[cond] or "none"
            for x in tr:
                stride_rows.append(dict(trial=name, fold=fold, condition=cond, category=CATEGORY[cond], label=lab,
                                        scored=x["rho_l"] is not None, state=x["active"] or "none",
                                        **{k: x[k] for k in ("k", "t", "a", "warmup", "d", "rho_l", "rho_r", "rho_off_l", "rho_off_r",
                                                             "active", "episode", "cues", "capped", "vib", "level")}))
    tr2, st2 = pd.DataFrame(trial_rows), pd.DataFrame(stride_rows)
    tr2.to_csv(OUT / "trials.csv", index=False)
    st2.round(5).to_csv(OUT / "strides.csv", index=False)
    (OUT / "folds.json").write_text(json.dumps(folds, indent=1))
    tr1 = pd.read_csv(V1 / "trials.csv")
    tr1 = tr1[tr1.method == "stl"]
    st1 = pd.read_csv(V1 / "strides.csv")

    L = ["# Version 2 (hysteresis) on the insole recordings", "",
         f"Same folds and start thresholds as version 1; stop threshold c_off = {kappa:.1f} x c_on (carried over from the simulator);",
         f"at most {max_cues} vibrations per episode.", "",
         "| fold | baseline | c_on | c_off |", "|---|---|---|---|"]
    L += [f"| {f['fold']} | {f['baseline']:+.1f} | {f['c_left']:.1f} | {f['c_off']:.1f} |" for f in folds]
    L += ["", "## Per trial", "", "| condition | expected | v1 passed | v2 passed | vibrations L/R per trial, v1 | vibrations L/R per trial, v2 |",
          "|---|---|---|---|---|---|"]
    for c in CONDITIONS:
        a, b = tr1[tr1.condition == c].sort_values("fold"), tr2[tr2.condition == c].sort_values("fold")
        L.append(f"| {c} | {EXPECTED[c] or 'none'} | {int(a.passed.sum())}/{len(a)} | {int(b.passed.sum())}/{len(b)} | "
                 + ", ".join(f"{x}/{y}" for x, y in zip(a.vib_left, a.vib_right)) + " | "
                 + ", ".join(f"{x}/{y}" for x, y in zip(b.vib_left, b.vib_right)) + " |")
    L += ["", "| category | trials | v1 passed | v2 passed |", "|---|---|---|---|"]
    for cat in ("balanced", "longer", "heavy"):
        a, b = tr1[tr1.category == cat], tr2[tr2.category == cat]
        L.append(f"| {cat} | {len(a)} | {int(a.passed.sum())}/{len(a)} | {int(b.passed.sum())}/{len(b)} |")
    m1, m2 = tr1[tr1.category != "heavy"], tr2[tr2.category != "heavy"]
    L.append(f"| **main result (balanced + longer)** | {len(m1)} | {int(m1.passed.sum())}/{len(m1)} | {int(m2.passed.sum())}/{len(m2)} |")
    sc1, sc2 = st1[st1.scored], st2[st2.scored]
    L += ["", "## Per stride (strides with a full 3-stride window)", "",
          "Version 1: is a formula holding (left / right / none). Version 2: which foot's episode is active (left / right / none).", "",
          "| category | v1 correct | v2 correct |", "|---|---|---|"]
    for cat in ("balanced", "longer", "heavy"):
        a, b = sc1[sc1.category == cat], sc2[sc2.category == cat]
        L.append(f"| {cat} | {100 * (a.stl_verdict == a.label).mean():.0f} % | {100 * (b.state == b.label).mean():.0f} % |")
    L += ["", "On the recordings the two versions differ only after a first vibration: version 2 keeps the episode open",
          "through single strides that dip inside the start threshold. The recordings are short (6-15 strides after",
          "warm-up) and have no wearer who responds, so the closed-loop runs are where version 2 is really tested.", ""]
    (OUT / "summary.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
