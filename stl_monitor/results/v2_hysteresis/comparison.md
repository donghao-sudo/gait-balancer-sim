# Version 1 (single threshold) vs version 2 (hysteresis), with the machine-learning baseline

| test | version 1 | version 2 | ML baseline (logistic regression) |
|---|---|---|---|
| **insole recordings**: main result (balanced + longer stance) | 13/15 | 13/15 | 11/15 |
| insole: balanced walking without vibration | 7/9 | 7/9 | 5/9 |
| insole: longer stance, correct foot | 6/6 | 6/6 | 6/6 |
| insole: carried weight (hard) | 0/6 | 0/6 | 4/6 |
| **bench** (20 weakened runs, strength 0.5-0.25): falls (no feedback: 9/20) | 3/20 | 3/20 | - |
| bench: R4 held, walk settles near healthy (no feedback: 0/20) | 1/20 | 13/20 | - |
| bench: final calf strength (no feedback: 0.36) | 0.77 | 0.87 | - |
| bench: load asymmetry, last 15 s, strength 0.5-0.3 (healthy about -6; no feedback -51.0) | -11.3 | -6.3 | - |
| bench: vibrations per run | 4.1 | 5.3 | - |
| bench: healthy walker never vibrated | 5/5 | 5/5 | - |
| bench: weak foot vibrated (R3) | 0 | 0 | - |
| **falsification** (241 / 240 runs): healthy runs with a false vibration (R2) | 3/20 runs (3 vibrations) | 2/20 runs (2 vibrations) | - |
| falsification: grid cells where the walker falls (R1) | 23/80 | 23/80 | - |
| falsification: grid cells where the walk does not settle (R4) | 76/80 | 61/80 | - |
| falsification: mildest R4 counterexample | strength 0.63, gain 0.077, delay 0.89 s | strength 0.63, gain 0.032, delay 0.89 s | - |
| falsification: weak foot vibrated (R3) | 0 in 196 runs | 1 in 195 runs | - |
| **rtamt**: traces on which every property held | 237/237 | 245/245 (0 episode-state mismatches) | - |

The ML baseline was evaluated only on the insole recordings, on the same 3 folds, and was trained on
labelled examples of every condition (the STL policies never see imbalanced walking). It was not run
in the simulator, so it has no closed-loop or falsification results.
