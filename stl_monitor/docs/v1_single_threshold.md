# STL gait-imbalance monitor, version 1 (single threshold)

> Paths on this page are relative to the `stl_monitor/` folder. Commands are run from the repository
> root (where `test_policy.py` is), with `PY=third_party/Kinesis/.venv/bin/python`.

> **There are two versions.** This page is **version 1**: one threshold decides both when to start and
> when to stop vibrating. Falsification found that this cannot satisfy both "never vibrate a healthy
> walker" and "keep going until the walk is back to normal", so **version 2** separates the start and
> stop thresholds (hysteresis): see [v2_hysteresis.md](v2_hysteresis.md). For a plain-language
> overview of the whole project, see [the project summary](../README.md).

A live monitor for the 4-sensor pressure insole. It judges every stride and vibrates the
**overloaded** foot ("move weight off this foot"). It is an STL runtime monitor whose thresholds are
learned from balanced walking, with the cue logic as a small state machine whose LTL properties are
checked. It is tested two ways: by replaying the insole recordings in `data/gait_data_1/` live, and in
closed loop on the MuJoCo walker of this repository, including falsification.

Results: [hardware](../results/v1_single_threshold/hardware/summary.md) · [simulator calibration](../results/v1_single_threshold/sim/calibration.md) ·
[closed-loop bench](../results/v1_single_threshold/sim/bench.md) · [falsification](../results/v1_single_threshold/sim/falsification.md) ·
[rtamt cross-checks](../results/v1_single_threshold/checks.md) · [what-ifs](../results/v1_single_threshold/sim/tradeoffs.md) · figures in
[`results/v1_single_threshold/figures/`](../results/v1_single_threshold/figures) · demo video `results/v1_single_threshold/demo_s0.25_seed4.mp4` (calf strength 0.25:
without feedback the walker falls at 12 s; with the monitor, six vibrations of the right foot bring
the calf back to 0.85 and it walks the full 90 s).

## Results at a glance

**Insole recordings** (21 real trials, replayed live; 3 folds by trial number, each trial tested by
a monitor fitted without it):

| | trials passed | per-stride verdict correct |
|---|---|---|
| balanced walking (normal, fast, slow): no vibration | 7/9 | 97 % |
| one foot held longer (left_longer, right_longer): the correct foot, never the other | 6/6 (first vibration at stride 5) | 94 % |
| **main result** | **13/15** | |
| weight carried on one side (left_heavy, right_heavy), scored separately | 0/6 | 0 % |
| logistic regression on the same folds (comparison only, trained on labelled imbalance too) | 11/15 main, 4/6 heavy | 89 % / 100 % / 19 % (balanced / longer / heavy) |

The carried-weight conditions are missed as predicted: right-heavy is indistinguishable from normal
walking in timing, and the pressure readings track insole seating rather than load. Live step
detection on the 70 generated trials: 98 % of landings found (timing -5 +- 27 ms after the labels'
59 ms definition offset), 91 % of foot lifts.

**Closed loop on the simulator** (left calf weak from t = 0; 5 test seeds per level; 90 s):

| calf strength | falls without / with the monitor | load asymmetry at the end without / with (healthy -4) |
|---|---|---|
| 1.0 | 0/5 / 0/5 (no vibration) | -6 / -6 |
| 0.5 | 1/5 / 0/5 | -41 / -11 |
| 0.4 | 0/5 / 0/5 | -50 / -12 |
| 0.3 | 3/5 / **0/5** | -62 / -12 |
| 0.25 | 5/5 / 3/5 | -60 / -36 |

The weak foot was never vibrated (R3: 0 violations in the 40 weakened bench runs and 196 falsification runs). The threshold
learned on the insole recordings, carried over unchanged, prevents the same falls but leaves more
asymmetry (about -17).

**Falsification** (241 runs; calf strength 0.2-1.0, wearer response gain 0.02-0.10, reaction delay
0.35-1.5 s, seed):
- R2 is falsified: 3 of 20 healthy runs got one false vibration in 90 s (the bench seeds had come
  within 0.2 points).
- R1 (never falls) fails at calf strength about 0.2-0.25, where the walker falls within 6-14 s,
  before 3 strides of evidence exist; there it saves 2/5 runs that fall without feedback. The
  mildest counterexample found (strength 0.37 with the weakest response) did not reproduce on 5
  other seeds (0/5 falls).
- R4 (settles within 10 points of the healthy walker from 60 s) fails almost everywhere (76/80 grid
  cells) and on the bench (1/20 weakened runs held it), down to calf strength 0.63 (gain 0.077,
  delay 0.89 s) on all 5 confirmation seeds. The cause is a genuine conflict
  between requirements, shown by the what-ifs: the monitor stops vibrating once its timing signal is
  back inside its learned band, which leaves about 7 points of load asymmetry. A threshold small
  enough to satisfy R4 (half the tightest value: R4 held in 10/10 runs) vibrates the healthy walker
  in 5/5 runs, violating R2. No single threshold on this signal satisfies both; a hysteresis
  (start vibrating at c, stop only well inside the band) is the natural next design step.
- A shorter wait between vibrations does not rescue the severest cases (2-3/5 falls with a 1-stride
  wait as with 4): the limit is the time needed to gather evidence and the 0.10 strength restored
  per vibration, not the no-chattering rule.

**Cross-check with rtamt** (the course's STL library, separate environment): 237 monitor traces
(21 replays, 216 closed-loop runs, 15 428 strides) re-evaluated; the hand-written monitor's
robustness matches rtamt to 1e-5 on all 43 550 values; P1-P4 hold on every trace; R1 and R4 match the
run logs. The monitor takes 0.006 ms per 10 ms frame on average (99.99 % under 0.41 ms).

## How it works

```
insole sample (50 Hz counts or 100 Hz newtons)
   -> step detector            landing, heel lift, foot lift per foot, live      gaitmon/steps.py
   -> stride value             a = 100 (L - R) / mean(L, R) of the heel-down times   gaitmon/monitor.py
                               d = a - baseline (the wearer's own normal walk)
   -> STL formulas             phi_L = H[0,2](d > c)     left foot overloaded
                               phi_R = H[0,2](d < -c)    right foot overloaded
                               robustness rho = min over the last 3 strides of (d - c) or (-d - c)
   -> cue state machine        READY -phi-> vibrate that foot, WAIT 4 strides -> READY
   -> vibrate None / "left" / "right", strength 1-3 from rho
```

**Why heel-down time and not pressure.** The heel sensors saturate whenever the foot is down, so
they are contact switches. The forefoot readings mostly reflect how the insole sits in the shoe: with
the foot in the air the left forefoot reads 114-222 counts in the normal trials and 0-10 in all six
heavy trials, a shift larger than the effect of the carried weight. Timing (how long each heel
stays down) is measurable on the insole and on the simulator alike, in seconds, so no unit
conversion is needed between the two.

**Step detection (live, no look-ahead).** Insole (`HwStepDetector`): a heel jump from low to >= 3000
counts within 100 ms is a landing; the heel falling below 3000 is the heel lift (a contact shorter
than 0.1 s is a bounce); the foot lift is when the forefoot falls to 20 % above the lowest reading of
that foot's previous swing (a provisional foot lift is withdrawn if the forefoot climbs back above
40 % before the heel lifts); a heel reading that jumps from above 800 straight to 0 is a loose wire
and the last value is held. Simulator (`SimStepDetector`, stand-in, see below): force thresholds with
hysteresis and the same 0.1 s bounce rule as the bench's ground truth.

**Learning the thresholds (parametric STL mining).** From balanced walking only: the baseline is the
mean stride value of the normal walks; `c` is the tightest value at which no 3-stride window of
the balanced walks (normal, fast, slow) satisfies either formula, widened by 25 % (fixed in advance).
One `c` serves both feet. Fitting a separate `c` per foot was the first plan; it fails with this
little data, because the balanced trials lean to one side and almost no window lies entirely on the
other, so that side's tightest threshold collapses to about 0 (visible on the training data alone;
both versions are reported in the hardware results). The monitor never sees an example of
imbalance, so it can be judged fairly on imbalance it was not fitted to.

**Cue logic and its properties.** One transition per stride. Checked with rtamt on every hardware
replay and every simulator run:

| property | LTL (stride time, v = vibrate either foot) |
|---|---|
| P1 no chattering | G( v -> not once[1:4] v ) |
| P2 justified | G( (vibrate left -> phi_L) and (vibrate right -> phi_R) ) |
| P3 responsive | G( (phi_L and not once[1:4] v) -> vibrate left ), same for the right |
| P4 one foot | G( not (vibrate left and vibrate right) ) |

**System requirements (simulator, on ground truth, not on the monitor's estimates).**

| | requirement | STL | robustness |
|---|---|---|---|
| R1 | never falls | G(z_pelvis > 0.7 m) | min z - 0.7 |
| R2 | the healthy walker is never vibrated | G(not v) at calf strength 1.0 | - max over strides of max(rho_L, rho_R) |
| R3 | the weak foot is never vibrated | G(v -> foot != weak foot) | Boolean |
| R4 | the walk settles | G[60 s, end] abs(x - h) <= 10 | min of 10 - abs(x - h) |

x is the 5-stride rolling mean of the ground-truth load asymmetry (per-step load impulse) and h the
healthy walker's value; a run that falls counts as not settled (rho4 = -10).

## Running it

Setup (once). Linux: `./setup.sh && stl_monitor/setup_checks.sh`. macOS (Apple Silicon): `brew install uv
git-lfs && stl_monitor/setup_macos.sh` (it runs `stl_monitor/setup_checks.sh` too). rtamt lives in its own environment,
`third_party/rtamt-venv`, because its parser runtime conflicts with the one the walker's Hydra
config needs. On macOS MuJoCo needs `MUJOCO_GL=cgl` (the scripts below set it).

```bash
PY=third_party/Kinesis/.venv/bin/python
$PY -m pytest stl_monitor/tests -q                                # unit tests (no simulator)
$PY stl_monitor/experiments/v1_single_threshold/hw_eval.py        # insole: step detection + 3-fold replay + logistic regression (~10 s)
$PY stl_monitor/experiments/v1_single_threshold/sim_calibrate.py  # walker baseline/threshold from healthy seeds 1, 9, 10 (~1 min)
$PY stl_monitor/experiments/v1_single_threshold/sim_bench.py      # 75 closed-loop runs on the bench's 5 levels x 5 seeds (~10 min, 10 cores)
$PY stl_monitor/experiments/v1_single_threshold/sim_falsify.py    # R2 runs, 80-run grid, Nelder-Mead, confirmation (~45 min)
$PY stl_monitor/experiments/v1_single_threshold/sim_tradeoffs.py  # what-ifs: wait vs falls, threshold vs R2/R4 (100 runs, ~10 min)
$PY stl_monitor/experiments/v1_single_threshold/make_video.py     # side-by-side demo at calf strength 0.25
$PY stl_monitor/experiments/v1_single_threshold/make_figures.py   # results/v1_single_threshold/figures/*.png
third_party/rtamt-venv/bin/python stl_monitor/experiments/v1_single_threshold/run_checks.py   # rtamt re-check of every trace
```

The monitor also plugs into the bench directly:
`MUJOCO_GL=cgl $PY test_policy.py --policy stl_monitor/gaitmon/sim_bridge.py:STLPolicy`.

Raw simulator runs are written to `results/v1_single_threshold/sim/runs/` (ignored by git); everything summarised in
`results/v1_single_threshold/` is regenerated from them.

## For the simulator connection (original developer)

`gaitmon/sim_bridge.py` and `SimStepDetector` in `gaitmon/steps.py` are a minimal **stand-in** for
the simulator connection you own, written against the agreed interface so the closed-loop work
could go ahead. Replace them freely; keep this contract:

- Call `GaitMonitor.on_step(side, t_land, t_heel_lift, t_foot_lift)` (seconds; `None` if an event
  was not detected) once per completed step. It returns `None`, `"left"` or `"right"`: the foot to
  vibrate (the overloaded foot).
- The bench cue is the **other** leg: vibrate right = cue `"left"` (the weak left leg should take
  more load).
- Parameters: `results/v1_single_threshold/sim/calibration.json`, key `monitor` (walker's own calibration) or
  `hardware_transfer` (insole threshold).
- Wanted in the bench itself: pelvis height in `timeline.csv` (R1 needs it as a number; for now
  `gaitmon/simrun.py` logs it with a thin wrapper around the walker) and per-run response gain and
  delay (for now set through `test_policy.RESPONSE` before each run). `test_policy.py` is unchanged.

## Files

| path | what |
|---|---|
| `gaitmon/steps.py` | live step detectors (insole counts; simulator newtons) |
| `gaitmon/monitor.py` | stride values, STL formulas, cue state machine; `on_step` interface |
| `gaitmon/learn.py` | baseline and threshold mining from balanced walking |
| `gaitmon/hardware.py` | recordings, condition labels, live replay |
| `gaitmon/requirements.py` | R1-R4 with robustness |
| `gaitmon/sim_bridge.py` | bench policy (stand-in for the developer's connection) |
| `gaitmon/simrun.py` | closed-loop runs through `test_policy.run`, parallel workers, Nelder-Mead chains |
| `gaitmon/checks.py` | rtamt re-check of formulas, P1-P4, R1 and R4 (and version 2's P1-P6) |
| `gaitmon/falsification.py` | the falsification campaign, shared with version 2 |
| `gaitmon/hysteresis.py`, `experiments/v2_hysteresis/`, `results/v2_hysteresis/` | version 2, see [v2_hysteresis.md](v2_hysteresis.md) |
| `experiments/v1_single_threshold/` | the scripts above (hardware evaluation, calibration, bench, falsification, what-ifs, video, figures, checks) |
| `tests/test_gaitmon.py` | unit tests |
| `setup_macos.sh`, `setup_checks.sh` | macOS walker setup; rtamt environment |
| `results/v1_single_threshold/` | summaries, figures, demo video |

## Limits

- One participant, 3 recordings per condition, about 6-15 strides each after warm-up; three against
  three trials cannot show better than p = 0.10. The hardware numbers are indicative.
- Carrying a weight on one side is not detectable with this insole by timing (right-heavy is
  indistinguishable from normal walking) and the pressure readings are dominated by sensor seating.
- Thresholds come from about 6 balanced recordings per fold; some false vibrations on held-out
  balanced trials are expected (see the results).
- The simulated wearer's response to a vibration is assumed (falsification searches over it), the
  walker is one body at one speed on level ground, and only the left calf is weakened (with a weak
  right calf the walker falls within seconds at 0.4 whatever any policy does).
