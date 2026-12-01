# Gait simulation: detection and closed-loop balance feedback

Reference symmetry index of this walker (calibration seeds): +39.0 % (single-stride sd 12.6). Cue when the 5-stride mean deviates by more than 12 points.

## Event detection vs simulator ground truth (all runs pooled)

| tolerance | event | TP | FP | FN | precision | recall | F1 |
|---|---|---|---|---|---|---|---|
| ±30 ms | HS | 2519 | 0 | 3 | 1.000 | 0.999 | 0.999 |
| ±30 ms | TO | 971 | 1548 | 1551 | 0.385 | 0.385 | 0.385 |
| ±50 ms | HS | 2519 | 0 | 3 | 1.000 | 0.999 | 0.999 |
| ±50 ms | TO | 2250 | 269 | 272 | 0.893 | 0.892 | 0.893 |
| ±100 ms | HS | 2519 | 0 | 3 | 1.000 | 0.999 | 0.999 |
| ±100 ms | TO | 2519 | 0 | 3 | 1.000 | 0.999 | 0.999 |

## Timing and latency

| quantity | mean | sd | MAE | p95 | max |
|---|---|---|---|---|---|
| HS timestamp error (ms) | +8.0 | 2.9 | 8.0 | 12.0 | 16.0 |
| TO timestamp error (ms) | +34.3 | 10.9 | 34.4 | 53.0 | 60.0 |
| HS decision latency (ms) | +8.0 | 2.9 | 8.0 | 12.0 | 16.0 |
| TO decision latency (ms) | +119.7 | 12.3 | 119.7 | 141.0 | 150.0 |
| compute time per 10 ms frame (ms) | 0.0128 | 0.0028 | - | 0.0150 | 0.2260 |
| cue after the toe-off that completed the evidence (ms) | 116 | - | - | - | 141 |

## Scenarios

| scenario | runs | falls | cues per run | first cue after onset (s) | final left calf strength | SI first 10 s | SI last 15 s |
|---|---|---|---|---|---|---|---|
| healthy | 5 | 0 | [0, 0, 0, 0, 2] | - | [1.0, 1.0, 1.0, 1.0, 1.0] | +35.2 | +40.5 |
| open_loop | 5 | 0 | [9, 9, 9, 9, 9] | [7.3, 7.7, 7.3, 6.7, 7.2] | [0.5, 0.5, 0.5, 0.5, 0.5] | +18.4 | +18.0 |
| closed_loop | 5 | 0 | [4, 3, 3, 3, 4] | [7.3, 7.7, 7.3, 6.7, 7.2] | [0.9, 0.8, 0.8, 0.8, 0.9] | +19.7 | +36.4 |
| sudden | 5 | 1 | [4, 4, 3, 2, 3] | [3.3, 5.2, 8.2, 5.7, 4.2] | [0.9, 0.9, 0.8, 0.7, 0.7] | +20.3 | +35.2 |
