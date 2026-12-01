# Gait simulation: detection and closed-loop balance feedback

Reference symmetry index of this walker (calibration seeds): -4.2 % (single-stride sd 5.7). Cue when the 3-stride mean deviates by more than 10 points.

## Event detection vs simulator ground truth (all runs pooled)

| tolerance | event | TP | FP | FN | precision | recall | F1 |
|---|---|---|---|---|---|---|---|
| ±30 ms | HS | 2274 | 1 | 0 | 1.000 | 1.000 | 1.000 |
| ±30 ms | TO | 187 | 2082 | 2087 | 0.082 | 0.082 | 0.082 |
| ±50 ms | HS | 2274 | 1 | 0 | 1.000 | 1.000 | 1.000 |
| ±50 ms | TO | 2216 | 53 | 58 | 0.977 | 0.974 | 0.976 |
| ±100 ms | HS | 2274 | 1 | 0 | 1.000 | 1.000 | 1.000 |
| ±100 ms | TO | 2245 | 24 | 29 | 0.989 | 0.987 | 0.988 |

## Timing and latency

| quantity | mean | sd | MAE | p95 | max |
|---|---|---|---|---|---|
| HS timestamp error (ms) | +8.9 | 3.5 | 8.9 | 15.0 | 21.7 |
| TO timestamp error (ms) | +35.5 | 13.7 | 37.4 | 45.0 | 55.0 |
| HS decision latency (ms) | +8.9 | 3.5 | 8.9 | 15.0 | 21.7 |
| TO decision latency (ms) | +121.2 | 14.6 | 121.2 | 133.3 | 145.0 |
| compute time per 10 ms frame (ms) | 0.0139 | 0.0044 | - | 0.0170 | 0.4597 |
| cue after the toe-off that completed the evidence (ms) | 122 | - | - | - | 247 |

## Scenarios

| scenario | runs | falls | cues per run | first cue after onset (s) | final left calf strength | SI first 10 s | SI last 15 s |
|---|---|---|---|---|---|---|---|
| healthy | 5 | 0 | [0, 0, 0, 0, 0] | - | [1.0, 1.0, 1.0, 1.0, 1.0] | -2.9 | -4.0 |
| open_loop | 5 | 0 | [12, 12, 12, 12, 12] | [6.8, 6.8, 6.9, 6.9, 6.8] | [0.5, 0.5, 0.5, 0.5, 0.5] | -34.4 | -37.9 |
| closed_loop | 5 | 0 | [4, 5, 4, 5, 6] | [6.8, 6.8, 6.9, 7.0, 7.2] | [0.9, 1.0, 0.9, 1.0, 1.0] | -32.0 | -7.2 |
| sudden | 5 | 0 | [5, 5, 5, 4, 5] | [2.7, 1.6, 2.2, 1.9, 2.9] | [1.0, 1.0, 1.0, 0.9, 1.0] | -26.4 | -5.1 |
