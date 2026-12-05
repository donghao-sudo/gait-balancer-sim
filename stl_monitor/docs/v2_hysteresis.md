# STL gait-imbalance monitor, version 2 (hysteresis)

> Paths on this page are relative to the `stl_monitor/` folder. Commands are run from the repository
> root (where `test_policy.py` is), with `PY=third_party/Kinesis/.venv/bin/python`.

Version 2 changes one thing about [version 1](v1_single_threshold.md): it uses **separate start and stop
thresholds** for the vibration. Everything else is the same: the insole, the step detection, the
signal (how long each heel stays down, left against right, compared with the wearer's normal walk),
the 4-stride wait between vibrations, and every test. Plain-language overview of the whole project:
[the project summary](../README.md).

**Outcome in one line:** version 2 fixes the problem it was built for (the walk now settles back near
healthy in 13 of 20 weakened simulator runs instead of 1 of 20) at the cost of about one extra
vibration per run, with no loss on the insole recordings. It does not fix the two problems it was not
designed for: rare false vibrations of a healthy walker, and falls under very severe weakness.
Falsification also found one new failure: once version 2 had fully restored the weak leg, a false
alarm vibrated that leg once (section 5).

Full side-by-side table: [results/v2_hysteresis/comparison.md](../results/v2_hysteresis/comparison.md).

## 1. Why version 1 was limited

Version 1 vibrates when 3 strides in a row are beyond a threshold `c`, and stops as soon as that
stops being true. Falsification of version 1 found:

1. **The walk did not settle (R4).** After the vibrations, the walk should return to within 10 points
   of a healthy walker's load balance from 60 s on. That held in only **1 of 20** weakened bench runs
   and failed in **76 of 80** falsification grid cells. Version 1 restored the weak calf to about
   0.84 of full strength and then stopped, leaving about 7 points of imbalance.
2. **The cause was the single threshold.** The same `c` decides when to start and when to stop.
   A what-if run of thresholds showed no single value works:

   | threshold c | healthy walkers vibrated (R2) | weakened walks that settled (R4) |
   |---|---|---|
   | 11.5 (learned) | 0/5 | 0/10 |
   | 9.2 | 3/5 | 4/10 |
   | 6.9 | 5/5 | 7/10 |
   | 4.6 | 5/5 | 10/10 |

   A `c` low enough to keep vibrating until the walk is healthy also vibrates healthy walkers.
3. **It was not the wait between vibrations.** Shortening the 4-stride wait barely changed outcomes
   (at calf strength 0.25: 2-3 of 5 falls with any wait from 1 to 4 strides).
4. **Separately:** R2 was falsified (3 of 20 healthy runs got one false vibration), with `c` learned
   from only 3 healthy walks.

## 2. Why hysteresis

Hysteresis is the thermostat solution: switch the heating on at 18 degrees and off at 21, instead of
on and off at 20. Applied here, it **decouples the two jobs** that the single threshold could not do
at once:

- the **start** threshold `c_on` stays high, so a healthy walker is not vibrated (R2);
- the **stop** threshold `c_off` is low, so vibration continues until the walk is genuinely back to
  normal (R4).

It also fits the course: the monitor becomes a two-mode hybrid automaton (idle / episode active),
the episode is a past-time STL formula with the "since" operator, and rtamt can check it. A cap on
vibrations per episode bounds nagging, because a real wearer may not respond at all.

## 3. Design

Same stride value as version 1: `d = 100 (L - R) / mean(L, R)` of the heel-down times, minus baseline.

```
start    phi_on_L  = historically[0:2](d > c_on)       3 strides in a row overloaded on the left
stop     phi_off_L = historically[0:1](d < c_off)      2 strides in a row back below c_off  (c_off < c_on)
episode  active_L  = (not phi_off_L) since phi_on_L     started and not yet stopped
vibrate  vib_L     = active_L and not once[1:4](vib) and fewer than 10 vibrations this episode
```

and the mirror image for the right foot. In words: start like version 1; then keep vibrating the
overloaded foot every 5 strides (even if a stride dips back inside `c_on`) until 2 strides in a row
are back below `c_off`; never more than 10 vibrations per episode, after which it stays quiet until
the episode ends. Code: [`gaitmon/hysteresis.py`](../gaitmon/hysteresis.py) (version 1,
[`gaitmon/monitor.py`](../gaitmon/monitor.py), is unchanged). Same `on_step` interface, so it plugs into
the bench the same way: `MUJOCO_GL=cgl $PY test_policy.py --policy stl_monitor/gaitmon/sim_bridge.py:HysteresisPolicy`.

**Properties checked with rtamt on every trace** (version 1's P1-P4 adapted, plus two new ones):

| property | meaning |
|---|---|
| P1 | no vibration within 4 strides of another |
| P2 | a foot is vibrated only during that foot's episode |
| P3 | during an episode, once the wait is over and below the cap, it vibrates |
| P4 | never both feet |
| P5 (new) | never vibrates a foot whose stop formula holds |
| P6 (new) | at most 10 vibrations per episode |

rtamt recomputes the episode state `(not phi_off) since phi_on` from the stride values on its own,
so P2, P3 and P6 do not trust the monitor's bookkeeping.

## 4. How the thresholds were chosen (no test data)

Test runs stay untouched: bench seeds 0, 4-7; confirmation seeds 11-15; R2 seeds 100-119.

- **Start threshold `c_on`**: same rule as version 1 (tightest value at which healthy walking never
  triggers, plus 25 %), but learned from **10 healthy walks instead of 3**, to make it less
  optimistic. Result: unchanged at **11.5 points**; the 7 extra walks produced no more extreme
  stretch than the first 3. So version 2 does not change false-vibration behaviour (R2).
- **Stop threshold `c_off = kappa x c_on`**, tuned on weak-calf runs that are not test runs (calf
  strength 0.5 and 0.3, seeds 1, 9, 10). Rule fixed before running: the largest kappa for which the
  walk settles (R4) in all 6 tuning runs. Chosen: **kappa = 0.3, `c_off` = 3.5 points**. The tuning was
  not sensitive: every kappa from 0 to 0.5 settled 5 or 6 of 6 runs
  ([table](../results/v2_hysteresis/sim/calibration.md)).
- **Insole recordings**: there is no closed loop to tune on, so `c_off` = 0.3 x each fold's `c_on`.

## 5. How it went

| test | version 1 | version 2 |
|---|---|---|
| insole recordings, main result (balanced + longer stance) | 13/15 | 13/15 |
| insole recordings, carried weight | 0/6 | 0/6 |
| bench, weakened runs: walk settles near healthy (R4) | 1/20 | **13/20** |
| bench, weakened runs: final calf strength (no feedback 0.36) | 0.77 | 0.87 |
| bench, strength 0.5-0.3: load asymmetry in the last 15 s (healthy about -6) | -11.3 | -6.3 |
| bench, weakened runs: falls (no feedback 9/20) | 3/20 | 3/20 |
| bench: vibrations per weakened run | 4.1 | 5.3 |
| bench: weak foot ever vibrated (R3) | never | never |
| bench: healthy walker vibrated | 0/5 | 0/5 |
| falsification: healthy runs with a false vibration (R2) | 3/20 | 2/20 |
| falsification grid, where the walker survives (strength 0.3-0.5): walk settles (R4) | 4/48 | **16/48** |
| ... of which with the bench's response gain 0.10 | 3/12 | **9/12** |
| falsification grid: cells where the walker falls (R1) | 23/80 | 23/80 (the same cells) |
| falsification: weak foot vibrated (R3) | 0 in 196 runs | **1 in 195 runs** (see below) |
| rtamt: traces on which every property held | 237/237 | 245/245 |

**Insole recordings.** Identical pass/fail (13/15 main, 0/6 carried weight): the recordings are
short (6-15 strides after warm-up) and have no wearer who responds, so the two versions only differ
after a first vibration. One side effect: after a false start on a balanced trial, the version 2
episode stays open longer (balanced strides classed correctly 84 % vs 97 %), although it caused no
extra vibrations in these recordings. [Details](../results/v2_hysteresis/hardware/summary.md).

**Closed loop.** At calf strength 0.5 to 0.3 version 2 restores the calf to 0.94-0.98 (version 1:
0.84-0.86) and the walk ends at -5 to -8 points of load asymmetry (version 1: -11 to -12; healthy
about -6). At 0.25 both versions keep 2 of 5 walkers upright that would all fall without feedback;
the other 3 fall within about 6-14 s, before 3 strides of evidence exist.
[Details](../results/v2_hysteresis/sim/bench.md), figures `results/v2_hysteresis/figures/`.

**Falsification** (240 runs, exactly version 1's campaign, [details](../results/v2_hysteresis/sim/falsification.md)).

- **R4 (settling) improved where feedback can help.** Where the walker survives (calf strength 0.3 to
  0.5), the walk settles in 16 of 48 grid cells (version 1: 4). With the bench's wearer response
  (gain 0.10) it is 9 of 12 (version 1: 3). With a very weak response (gain 0.02) neither version
  settles the walk: 10 vibrations x 0.02 restore at most 0.2 of strength, so the cap is reached first.
  The mildest R4 counterexample is at calf strength 0.63 for both, but version 2 needs a much weaker
  response to fail there (gain 0.032 against 0.077).
- **R1 (falls) is unchanged**, in exactly the same 23 grid cells: falls are decided in the first
  seconds, before the two versions behave differently.
- **R2 (false vibrations) is essentially unchanged**: 2 of 20 healthy runs got one false vibration
  (version 1: 3 of 20). The start rule is the same, so this is not a real improvement.
- **R3 (never vibrate the weak foot): one new counterexample.** In one run (calf strength 0.5,
  response gain 0.10, delay 1.1 s) version 2 had restored the calf to full strength by 34 s. At 79-81 s
  three lopsided strides of the now-healthy walk (26, 12 and 20 points against `c_on` = 11.5)
  started a left-foot episode, and the left (formerly weak) foot got one vibration before the episode
  ended. This is the R2 false-alarm problem appearing in a new place: it is reachable only because
  version 2 restores full strength, which version 1 never did. The simulated wearer ignores a cue for
  the wrong leg, but on a person it would be a wrong cue.
- **rtamt** re-checked all 245 version 2 traces: the episode state it derives from the stride values
  matches the monitor on every stride, and P1-P6 hold everywhere.

![version 1 vs version 2 on the bench](../results/v2_hysteresis/figures/fig_v2_bench.png)

## 6. What is still open

- **False vibrations (R2).** Hysteresis does not touch the start rule, and re-learning `c_on` from
  10 healthy walks did not raise it. Options: a statistical bound on healthy variability instead of
  the tightest observed value, a longer start window (4 strides: fewer false starts, later
  detection), or calibrating per wearer from a longer walk.
- **Very severe weakness.** At calf strength about 0.25 or below, falls happen before 3 strides of
  evidence exist. A shorter start window or a stronger first cue would trade against false alarms.
- **A false alarm after full recovery can cue the formerly weak foot (R3).** Same root cause as R2.
  Besides fixing R2, the monitor could re-learn the baseline once the walk has settled, or require a
  stronger start (e.g. 4 strides) for the foot opposite to the last episode.
- **More vibrations.** About 1.2 more per weakened run; the cap (10 per episode) bounds it, and with
  a weak wearer response the cap is reached.
- **Carried weight** is still undetectable with this insole (the sensors' limit, not the logic's).

## 7. Running it

```bash
PY=third_party/Kinesis/.venv/bin/python
$PY -m pytest stl_monitor/tests -q                                # unit tests, both versions
$PY stl_monitor/experiments/v2_hysteresis/calibrate.py            # c_on from 10 healthy walks, c_off tuning (46 runs, ~5 min)
$PY stl_monitor/experiments/v2_hysteresis/hw_eval.py              # insole recordings, compared with version 1
$PY stl_monitor/experiments/v2_hysteresis/bench.py                # 25 closed-loop runs, compared with version 1 (~3 min)
$PY stl_monitor/experiments/v2_hysteresis/falsify.py              # same campaign as version 1 (~240 runs, ~45 min)
$PY stl_monitor/experiments/v2_hysteresis/make_figures.py         # results/v2_hysteresis/figures/
$PY stl_monitor/experiments/v2_hysteresis/compare.py              # results/v2_hysteresis/comparison.md
third_party/rtamt-venv/bin/python stl_monitor/experiments/v2_hysteresis/run_checks.py   # rtamt: robustness, episodes, P1-P6, R1, R4
```

Version 1's scripts and results are in `experiments/v1_single_threshold/` and
`results/v1_single_threshold/`; version 2's in `experiments/v2_hysteresis/` and
`results/v2_hysteresis/`. Shared code: `gaitmon/steps.py` (step detection), `gaitmon/learn.py`
(threshold mining), `gaitmon/requirements.py` (R1-R4), `gaitmon/falsification.py` (the campaign both
versions go through), `gaitmon/simrun.py` (closed-loop runs).
