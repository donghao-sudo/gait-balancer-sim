# Gait simulation: detection and closed-loop balance feedback

Reference symmetry index of this walker (calibration seeds): -4.9 % (single-stride sd 5.5). Cue when the 3-stride mean deviates by more than 10 points.

## Event detection vs simulator ground truth (all runs pooled)

| tolerance | event | TP | FP | FN | precision | recall | F1 |
|---|---|---|---|---|---|---|---|
| ±30 ms | HS | 2276 | 1 | 2 | 1.000 | 0.999 | 0.999 |
| ±30 ms | TO | 145 | 2131 | 2132 | 0.064 | 0.064 | 0.064 |
| ±50 ms | HS | 2276 | 1 | 2 | 1.000 | 0.999 | 0.999 |
| ±50 ms | TO | 2228 | 48 | 49 | 0.979 | 0.978 | 0.979 |
| ±100 ms | HS | 2276 | 1 | 2 | 1.000 | 0.999 | 0.999 |
| ±100 ms | TO | 2256 | 20 | 21 | 0.991 | 0.991 | 0.991 |

## Timing and latency

| quantity | mean | sd | MAE | p95 | max |
|---|---|---|---|---|---|
| HS timestamp error (ms) | +8.7 | 3.5 | 8.7 | 15.0 | 21.7 |
| TO timestamp error (ms) | +36.2 | 12.2 | 37.6 | 45.0 | 58.3 |
| HS decision latency (ms) | +8.7 | 3.5 | 8.7 | 15.0 | 21.7 |
| TO decision latency (ms) | +121.8 | 13.0 | 121.8 | 135.0 | 148.3 |
| compute time per 10 ms frame (ms) | 0.0135 | 0.0094 | - | 0.0160 | 3.0866 |
| cue after the toe-off that completed the evidence (ms) | 126 | - | - | - | 243 |

## Scenarios

| scenario | runs | falls | cues per run | first cue after onset (s) | final left calf strength | SI first 10 s | SI last 15 s |
|---|---|---|---|---|---|---|---|
| healthy | 5 | 0 | [0, 0, 0, 0, 1] | - | [1.0, 1.0, 1.0, 1.0, 1.0] | -4.1 | -4.4 |
| open_loop | 5 | 0 | [12, 12, 12, 12, 12] | [7.0, 7.1, 6.6, 6.8, 6.7] | [0.5, 0.5, 0.5, 0.5, 0.5] | -39.5 | -39.1 |
| closed_loop | 5 | 0 | [7, 4, 4, 4, 5] | [7.0, 7.1, 6.6, 6.8, 6.7] | [1.0, 0.9, 0.9, 0.9, 1.0] | -37.4 | -6.5 |
| sudden | 5 | 0 | [5, 5, 4, 4, 6] | [2.8, 1.8, 1.8, 2.1, 3.1] | [1.0, 1.0, 0.9, 0.9, 1.0] | -26.8 | -6.2 |
