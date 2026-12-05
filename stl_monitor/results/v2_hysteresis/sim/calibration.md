# Version 2 (hysteresis): simulator calibration

Start threshold and baseline from 10 healthy walks (version 1 used 3); stop threshold tuned on weak-calf runs
that are not test runs (calf strength 0.5 and 0.3, seeds 1, 9, 10). No test seed was used.

| quantity | version 1 | version 2 |
|---|---|---|
| baseline (heel-down asymmetry) | -8.8 | -8.8 |
| start threshold c_on (tightest 9.2 + 25 %) | 11.5 | 11.5 |
| stop threshold c_off | (same as start) | 3.5 (kappa = 0.3) |
| vibrations per episode at most | - | 10 |
| healthy load asymmetry h (centre of R4) | -4.2 | -4.3 |

Stop-threshold tuning (6 runs per candidate; rule fixed in advance: the largest kappa with R4 held in all runs):

| kappa | c_off (points) | R4 held | falls | vibrations per run | final calf strength |
|---|---|---|---|---|---|
| 0.0 | 0.0 | 5/6 | 0/6 | 6.3 | 0.97 |
| 0.1 | 1.2 | 5/6 | 0/6 | 6.3 | 0.97 |
| 0.2 | 2.3 | 5/6 | 0/6 | 6.7 | 0.97 |
| 0.3 **chosen** | 3.5 | 6/6 | 0/6 | 6.0 | 0.97 |
| 0.4 | 4.6 | 5/6 | 0/6 | 5.5 | 0.93 |
| 0.5 | 5.8 | 5/6 | 0/6 | 5.3 | 0.93 |
