# Falsification: load symmetry vs the STL monitor

Same campaign for all three (stl_monitor/gaitmon/falsification.py): 80-cell grid over calf strength {0.2, 0.25, 0.3, 0.4, 0.5} x response gain {0.02, 0.04, 0.07, 0.10} x reaction delay {0.35, 0.7, 1.1, 1.5 s} (seed 0), 20 healthy walks (seeds 100-119), Nelder-Mead chains, confirmation on seeds 11-15.

| policy | R4 violated (grid cells) | R1 violated (grid cells) | healthy walks cued (R2) | wrong-leg cues (R3) | runs |
|---|---|---|---|---|---|
| STL monitor v1 | 76 / 80 | 23 / 80 | 3 / 20 | 0 in 196 runs | 241 |
| STL monitor v2 | 61 / 80 | 23 / 80 | 2 / 20 | 1 in 195 runs | 240 |
| Load symmetry | 22 / 80 | 2 / 80 | 1 / 20 | 1 in 195 runs | 240 |

Load symmetry has no robustness of its own: its R2/R3 are scored from the bench's cue log (Boolean). R1 and R4 are scored the same way for all three, from the simulator's ground truth.
