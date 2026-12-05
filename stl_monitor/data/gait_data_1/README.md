# Gait Balancer – FSR Insole Dataset

Two datasets, kept in separate folders. 

| Folder | What it is | Size |
|---|---|---|
| `real/` | The participant's raw insole recordings (session 3). Unedited, straight from the recorder. | 7 conditions × 3 trials + 3 calibration files |
| `generated/` | Data generated from the real recordings: real steps from the normal trials, re-timed and re-scaled to match each condition's real averages, with sensor imperfections added and exact ground-truth labels. | 7 conditions × 10 trials |

Use **`real/`** for the main results (does the system tell the conditions apart on real walking?).
Use **`generated/`** where you need things the real data can't give: exact heel-strike / toe-off
labels to measure detection error, more trials for training/testing, and known injected faults.
In the report, describe `generated/` as generated/simulated from the hardware recordings.

## Format (both folders)
Each trial is one CSV: `time_ms,LH,LF,RH,RF`, one row every 20 ms (50 Hz).
- LH / LF = left heel / left forefoot, RH / RF = right heel / right forefoot
- Values are raw ESP32 ADC counts (0–4095), not force
- Hardware: 4 FSRs in voltage dividers (heels 330 Ω, forefoot 10 kΩ) on an Adafruit Feather ESP32-S3

## Conditions
| Condition | What was done |
|---|---|
| `normal` | Normal walking |
| `fast` / `slow` | Faster / slower than normal |
| `left_longer` / `right_longer` | Deliberately staying longer on the left / right foot |
| `left_heavy` / `right_heavy` | Carrying a weight on the left / right side |

## `real/`
| File | Contents |
|---|---|
| `<condition>_<1-3>.csv` | One walking trial (recorder stops after ~20 heel strikes + 1 s; 12–27 s each) |
| `cal_both.csv` / `cal_left.csv` / `cal_right.csv` | 5 s standing on both feet / left only / right only |
| `../real_metrics.csv` | Per-trial metrics from `scripts/gait_metrics.py` |
| `../real_condition_means.csv` | Mean of the 3 trials per condition |

**Averages of the real trials (from `real_condition_means.csv`):**

| Condition | Stride (ms) | Stance L / R (fraction of stride) | Stance ratio L/R | Forefoot L / R (% BW) |
|---|---|---|---|---|
| normal | 1313 | 0.60 / 0.61 | 0.99 | 61 / 64 |
| fast | 960 | 0.59 / 0.61 | 0.97 | 54 / 64 |
| slow | 2447 | 0.58 / 0.60 | 0.97 | 61 / 77 |
| left_longer | 2057 | 0.76 / 0.35 | **2.18** | 56 / 66 |
| right_longer | 2037 | 0.34 / 0.79 | **0.43** | 47 / 78 |
| left_heavy | 1470 | 0.58 / 0.59 | 0.98 | 49 / 71 |
| right_heavy | 1387 | 0.57 / 0.62 | 0.93 | 48 / 69 |

What the real data shows:
- **Longer-stance conditions are clearly detectable** from timing: stance ratio ~2.2 : 1 and very
  consistent across the 3 repeats. They were also walked slower (stride ~2 s vs 1.3 s), so speed and
  asymmetry are mixed together in these conditions.
- **Speed is clear** from stride time; stance *fractions* barely change with speed.
- **Heavy loading has a small effect.** Right-heavy: right stance ~8% longer than left. Left-heavy:
  no timing difference. Forefoot loading drops on the left in *both* heavy conditions, so forefoot
  level alone doesn't tell you which side the weight is on.
- Forefoot values vary a lot trial to trial (SD up to ~10% BW), mostly from sensor seating.
  Timing features are more reliable than forefoot amplitude.

**Known issues in the real files (left as recorded, not edited):**
- **Right-heel dropouts:** the right heel occasionally reads exactly 0 while loaded (loose
  connection). Mostly single samples; worst cases are `fast_3` (79 samples total, up to 400 ms) and
  `slow_3` (one ~1 s gap at 25.2 s). None in `normal`, `left_longer` or `right_longer`.
  `scripts/gait_metrics.py` handles this by holding the last good value through any jump from a
  loaded value straight to 0.
- The left heel saturates (4095) for the whole stance, so heels are contact sensors only.
- Recorded tethered by USB cable, which slows walking.

## `generated/`
| File | Contents |
|---|---|
| `data/<condition>_<nn>.csv` | Sensor data: 10 left + 10 right heel strikes, then 1 s |
| `labels/<condition>_<nn>_events.csv` | **Ground truth:** exact heel-strike and toe-off time (ms) of every step |
| `labels/<condition>_<nn>_artifacts.csv` | Every imperfection deliberately added to that trial |
| `trials.csv` | One row per trial: condition, its parameters, count of each imperfection |
| `generator_settings.json` | Random seed and all generation settings |

How it was made: stance-phase templates (61 steps) were cut from the 3 real `normal` trials. Each
condition's stride time, stance fractions, left/right timing and forefoot level were set to the
3-trial real average above. Trials vary around those values (stride ±4% between trials and ±3%
between steps; loading ±5% between trials and ±6% between steps).

**Match to real:** every condition's mean stride, stance ratio and forefoot % BW is within 8% of the
real mean (most within 3%). See `real_vs_generated.png` and `real_vs_generated_metrics.csv`.

**Imperfections (deliberate error).** The labels are exact and unaffected, so you can measure
detection error against them.

| Type (in artifacts file) | What it looks like | How often |
|---|---|---|
| `preload` | Sensor reads 100–600 (sometimes 800–1800 on a heel) with the foot lifted | ~60% of sensors |
| (not logged) | Heel tails off over 150–450 ms after lift-off instead of dropping to 0 | Every step |
| `irregular_step` | One step with stance 0.8–1.25× normal, timing shifted up to ±80 ms | ~8% of steps |
| `heel_bounce` | Heel briefly touches 80–160 ms before the real heel strike | ~10% of steps |
| `dropout` | Sensor reads 0 for one sample or 0.2–1 s (loose wire) | ~0.6 per trial |
| `spike` | One-sample glitch to 1500–4095 | ~1 per trial |
| `drift` | Forefoot gain drifts up to ±8% over the trial (value = gain at end) | Every trial |

**Baseline performance** with the heel-strike rule below, matched to labels within ±150 ms:
95.5% of 1400 heel strikes found, 43 extra detections across 70 trials, timing SD 35 ms.
The recorder's on-board step counter gets exactly 20 steps in 49 of 70 trials (range 10–22).

**Timing offset:** labels mark where the heel *starts* rising; the ≥ 3000 threshold fires ~59 ms
later. That's a definition difference, not error, so subtract it before reporting timing error.

## Sensor notes and detection (both datasets)
- **Heels (LH, RH):** contact/timing only (they saturate at ~4095 when loaded).
- **Forefoot (LF, RF):** loading. Approximate % body weight = `LF / 3061 × 100`, `RF / 2998 × 100`
  (single-leg standing calibration from `real/cal_left.csv` and `real/cal_right.csv`; FSRs are nonlinear).
- **Don't treat "> 0" as "foot on the ground."** Sensors can rest at 100–2000 counts in the air.
  - heel strike = heel rises by ≥ 1500 to ≥ 3000 within 3 samples (60 ms)
  - toe-off = after the forefoot peak, where it has fallen 80% of the way to its swing minimum

## Scripts
`scripts/gait_metrics.py`: dropout repair, step detection and per-trial metrics (stride, stance,
stance ratio, right-heel phase, forefoot % BW). Needs `numpy` and `pandas`.
```
cd scripts
python3 gait_metrics.py ../real/*.csv --out real_metrics.csv
python3 gait_metrics.py ../generated/data/*.csv --out generated_metrics.csv
```

## Limitations (for the report)
- One participant, 3 real trials per condition.
- Generated data is built from that person's normal steps; it reproduces the condition averages,
  not new gait patterns. Report it as generated/simulated, and report results on `real/` separately.
- Imperfection types and rates are modelled on the real hardware problems seen; treat them as a
  stress test, not a measured error model.
- Earlier pilot sessions (1 and 2) are available from the participant if needed.
