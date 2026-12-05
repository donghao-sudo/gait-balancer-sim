# CARC results, run by run

Generated from `results/carc/v1/all_summary.csv` and `results/carc/v2/all_summary.csv` (the raw files
from CARC) and each run's `cues.csv`. The terminal output as printed is in `carc_runs.md`.

- **v1**: one comparison per stride. **v2** (current `policies/symmetry.py`): one comparison per step,
  evidence gated on cue + 0.35 s, recovery rules.
- Baseline = no policy; the baseline runs are identical in v1 and v2.
- *symmetry* = load symmetry over the last 15 s, `100 (L - R) / mean`, ground truth. Healthy walker: -4.6.
  For a run that fell, it covers its last 15 s before the fall.
- *final str.* = calf strength at the end (1.0 = fully recovered).

## Weak left calf, strength 1.0 (healthy)

| seed | baseline | v1 | v1 cues | v1 final str. | v1 symmetry | v2 | v2 cues | v2 final str. | v2 symmetry | baseline symmetry |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | walked 90 s | walked 90 s | 0 (0 wrong) | 1 | -4.2 | walked 90 s | 0 (0 wrong) | 1 | -4.2 | -4.2 |
| 4 | walked 90 s | walked 90 s | 0 (0 wrong) | 1 | -4 | walked 90 s | 0 (0 wrong) | 1 | -4 | -4 |
| 5 | walked 90 s | walked 90 s | 0 (0 wrong) | 1 | -5.3 | walked 90 s | 0 (0 wrong) | 1 | -5.3 | -5.3 |
| 6 | walked 90 s | walked 90 s | 0 (0 wrong) | 1 | -4.8 | walked 90 s | 0 (0 wrong) | 1 | -4.8 | -4.8 |
| 7 | walked 90 s | walked 90 s | 0 (0 wrong) | 1 | -4.9 | walked 90 s | 0 (0 wrong) | 1 | -4.9 | -4.9 |

Cue times (s):

| seed | v1 | v2 |
|---|---|---|
| 0 | none | none |
| 4 | none | none |
| 5 | none | none |
| 6 | none | none |
| 7 | none | none |

## Weak left calf, strength 0.5

| seed | baseline | v1 | v1 cues | v1 final str. | v1 symmetry | v2 | v2 cues | v2 final str. | v2 symmetry | baseline symmetry |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | walked 90 s | walked 90 s | 4 (0 wrong) | 0.9 | -4.2 | walked 90 s | 5 (0 wrong) | 1 | -5.4 | -38.8 |
| 4 | walked 90 s | walked 90 s | 4 (0 wrong) | 0.9 | -8.1 | walked 90 s | 5 (0 wrong) | 1 | -4.8 | -37 |
| 5 | walked 90 s | walked 90 s | 4 (0 wrong) | 0.9 | -10.9 | walked 90 s | 4 (0 wrong) | 0.9 | -11 | -38.5 |
| 6 | walked 90 s | walked 90 s | 4 (0 wrong) | 0.9 | -6.8 | walked 90 s | 5 (0 wrong) | 1 | -5.9 | -40.7 |
| 7 | fell at 16.77 s | walked 90 s | 4 (0 wrong) | 0.9 | -9 | walked 90 s | 5 (0 wrong) | 1 | -8.1 | -37.7 |

Cue times (s):

| seed | v1 | v2 |
|---|---|---|
| 0 | 3.35, 6.93, 14.89, 22.59 | 3.35, 4.71, 6.24, 10.25, 15.11 |
| 4 | 3.38, 7.97, 13.71, 21.48 | 3.38, 5, 10.07, 15, 37.49 |
| 5 | 4.32, 9.94, 17.87, 26.78 | 4.32, 5.53, 10.38, 15.41 |
| 6 | 3.29, 11.33, 18.28, 27.16 | 3.29, 4.48, 9.4, 12.25, 32.38 |
| 7 | 4.34, 11.21, 18.96, 28.91 | 4.34, 5.53, 7.82, 13.8, 74.01 |

## Weak left calf, strength 0.4

| seed | baseline | v1 | v1 cues | v1 final str. | v1 symmetry | v2 | v2 cues | v2 final str. | v2 symmetry | baseline symmetry |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | walked 90 s | walked 90 s | 5 (0 wrong) | 0.9 | -4.7 | walked 90 s | 6 (0 wrong) | 1 | -3.3 | -49.4 |
| 4 | walked 90 s | walked 90 s | 5 (0 wrong) | 0.9 | -9.2 | walked 90 s | 6 (0 wrong) | 1 | -5.4 | -53.2 |
| 5 | walked 90 s | walked 90 s | 5 (0 wrong) | 0.9 | -9.9 | walked 90 s | 6 (0 wrong) | 1 | -3.7 | -53.1 |
| 6 | walked 90 s | walked 90 s | 5 (0 wrong) | 0.9 | -8.2 | walked 90 s | 6 (0 wrong) | 1 | -3.4 | -46.7 |
| 7 | walked 90 s | walked 90 s | 5 (0 wrong) | 0.9 | -7.7 | walked 90 s | 6 (0 wrong) | 1 | -6.3 | -46.7 |

Cue times (s):

| seed | v1 | v2 |
|---|---|---|
| 0 | 3.35, 7.86, 15.89, 19.48, 47.95 | 3.35, 7.17, 8.42, 9.63, 18.44, 26.21 |
| 4 | 4.75, 8.32, 14.05, 17.5, 27.48 | 3.97, 5.32, 6.46, 9.3, 14.25, 20.87 |
| 5 | 3.31, 7.07, 10.59, 18.46, 74.62 | 3.31, 4.63, 5.82, 7.07, 8.22, 43.95 |
| 6 | 3.56, 6.16, 8.65, 16.5, 24.3 | 3.56, 4.84, 6.14, 8.39, 13.4, 24.6 |
| 7 | 3.48, 7, 12.8, 20.73, 29.53 | 3.48, 5.13, 6.3, 11.35, 21.35, 24.69 |

## Weak left calf, strength 0.3

| seed | baseline | v1 | v1 cues | v1 final str. | v1 symmetry | v2 | v2 cues | v2 final str. | v2 symmetry | baseline symmetry |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | fell at 75.71 s | walked 90 s | 6 (0 wrong) | 0.9 | -9.4 | walked 90 s | 7 (0 wrong) | 1 | -5.3 | -62.6 |
| 4 | fell at 42.04 s | fell at 7.11 s | 1 (0 wrong) | 0.4 | -58.2 | fell at 7.57 s | 3 (0 wrong) | 0.6 | -54.3 | -56.5 |
| 5 | fell at 15.54 s | walked 90 s | 6 (0 wrong) | 0.9 | -7.9 | walked 90 s | 7 (0 wrong) | 1 | -4 | -60.4 |
| 6 | fell at 51.41 s | walked 90 s | 6 (0 wrong) | 0.9 | -9.7 | walked 90 s | 7 (0 wrong) | 1 | -3.4 | -60.3 |
| 7 | fell at 9.51 s | walked 90 s | 6 (0 wrong) | 0.9 | -9.2 | walked 90 s | 7 (0 wrong) | 1 | -6 | -73 |

Cue times (s):

| seed | v1 | v2 |
|---|---|---|
| 0 | 3.52, 6.16, 11.92, 19.78, 29.82, 37.49 | 3.52, 4.84, 6.13, 7.29, 10.07, 11.8, 16.64 |
| 4 | 3.83 | 3.83, 5.76, 6.92 |
| 5 | 3.52, 6.09, 9.7, 17.6, 25.37, 54.09 | 3.52, 4.78, 6.17, 11.75, 12.9, 18.44, 23.37 |
| 6 | 3.9, 6.5, 12.4, 15.9, 23.64, 32.65 | 3.9, 5.26, 6.48, 8.74, 13.7, 22.44, 27.46 |
| 7 | 3.79, 7.53, 11.19, 13.59, 24.76, 32.4 | 3.79, 5.15, 6.34, 8.01, 9.2, 14.25, 54.74 |

## Weak left calf, strength 0.25

| seed | baseline | v1 | v1 cues | v1 final str. | v1 symmetry | v2 | v2 cues | v2 final str. | v2 symmetry | baseline symmetry |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | fell at 19.34 s | walked 90 s | 7 (0 wrong) | 0.95 | -6.9 | walked 90 s | 7 (0 wrong) | 0.95 | -8 | -52.9 |
| 4 | fell at 38.21 s | walked 90 s | 6 (0 wrong) | 0.85 | -10.7 | walked 90 s | 8 (0 wrong) | 1 | -6.5 | -68.9 |
| 5 | fell at 16.24 s | walked 90 s | 6 (0 wrong) | 0.85 | -13.3 | walked 90 s | 7 (0 wrong) | 0.95 | -7.4 | -66.1 |
| 6 | fell at 3.47 s | fell at 3.47 s | 1 (0 wrong) | 0.25 | -27.9 | fell at 3.47 s | 1 (0 wrong) | 0.25 | -27.9 | -27.9 |
| 7 | fell at 16.77 s | walked 90 s | 7 (0 wrong) | 0.95 | -6.5 | walked 90 s | 7 (0 wrong) | 0.95 | -5.6 | -65.9 |

Cue times (s):

| seed | v1 | v2 |
|---|---|---|
| 0 | 3.48, 6.19, 9.8, 13.31, 21.25, 31.12, 76.12 | 3.48, 4.9, 6.63, 7.8, 12.91, 15.64, 16.8 |
| 4 | 3.49, 6.03, 9.74, 15.65, 19.19, 27.1 | 3.49, 5.3, 6.53, 7.71, 8.9, 13.95, 19.96, 84.93 |
| 5 | 3.62, 6.16, 11.07, 14.48, 22.35, 53.38 | 3.62, 5.46, 6.7, 7.89, 12.89, 17.8, 34.24 |
| 6 | 3.31 | 3.31 |
| 7 | 3.61, 6.21, 10.06, 17.03, 24.91, 33.52, 44.56 | 3.61, 5.01, 6.89, 8.23, 9.36, 10.61, 27.03 |

## Weak right calf, strength 0.7

| seed | baseline | v1 | v1 cues | v1 final str. | v1 symmetry | v2 | v2 cues | v2 final str. | v2 symmetry | baseline symmetry |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | walked 90 s | walked 90 s | 2 (0 wrong) | 0.9 | +0.6 | walked 90 s | 2 (0 wrong) | 0.9 | +2 | +8 |
| 4 | fell at 44.67 s | walked 90 s | 3 (0 wrong) | 1 | -7 | walked 90 s | 2 (0 wrong) | 0.9 | +0.5 | +13.9 |
| 5 | walked 90 s | walked 90 s | 2 (0 wrong) | 0.9 | +0.6 | walked 90 s | 3 (0 wrong) | 1 | +3.3 | +9.8 |
| 6 | fell at 15.91 s | walked 90 s | 2 (0 wrong) | 0.9 | +1.6 | walked 90 s | 3 (0 wrong) | 1 | +0.3 | +9 |
| 7 | fell at 27.04 s | walked 90 s | 2 (0 wrong) | 0.9 | -2 | walked 90 s | 3 (0 wrong) | 1 | -5.1 | +13.1 |

Cue times (s):

| seed | v1 | v2 |
|---|---|---|
| 0 | 8.56, 30.46 | 9.21, 16.8 |
| 4 | 8.72, 16.26, 40.16 | 9.3, 16.98 |
| 5 | 8.57, 25.01 | 9.15, 16.73, 88.15 |
| 6 | 9.89, 30.82 | 10.44, 29.14, 81.09 |
| 7 | 5.2, 13.74 | 5.2, 10, 30.01 |

## Compute time per frame (ms)

| | mean over all frames, all runs | max single frame |
|---|---|---|
| v1 | 0.0107 | 0.597 |
| v2 | 0.0125 | 5.44 |

The 10 ms budget is the frame interval. The few maxima of ~5 ms are single frames in otherwise ~0.01 ms runs.
