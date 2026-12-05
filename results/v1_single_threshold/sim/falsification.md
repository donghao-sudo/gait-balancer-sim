# Falsification of the closed loop

241 closed-loop runs of 90 s. Inputs searched: left calf strength (0.2, 1.0), wearer response gain (0.02, 0.1) (strength restored per correct vibration), reaction delay (0.35, 1.5) s, seed.

## R2: the healthy walker

20 healthy runs (seeds 100-119): 3 with a vibration (R2 violated), each a single vibration in 90 s. Lowest rho2 = -1.1 points (negative = it vibrated); per-run values in falsification_r2.csv.

## Grid map, R1 (never falls): robustness = lowest pelvis height - 0.7 m

Rows: calf strength; columns: response gain; one table per reaction delay. Negative = requirement violated (counterexample).

Reaction delay 0.35 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 |
| 0.25 | +0.07 | -0.03 | +0.08 | -0.01 | -0.04 |
| 0.30 | +0.09 | +0.09 | +0.09 | +0.09 | +0.05 |
| 0.40 | +0.12 | +0.11 | +0.10 | +0.11 | +0.11 |
| 0.50 | +0.09 | +0.10 | +0.11 | +0.10 | +0.12 |

Reaction delay 0.70 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 |
| 0.25 | -0.00 | +0.04 | +0.09 | +0.09 | -0.04 |
| 0.30 | +0.09 | +0.08 | +0.09 | +0.09 | +0.05 |
| 0.40 | +0.11 | +0.10 | +0.11 | +0.11 | +0.11 |
| 0.50 | +0.11 | +0.11 | +0.10 | +0.10 | +0.12 |

Reaction delay 1.10 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 |
| 0.25 | -0.06 | +0.07 | +0.09 | +0.09 | -0.04 |
| 0.30 | +0.09 | +0.09 | +0.09 | +0.09 | +0.05 |
| 0.40 | +0.11 | +0.11 | +0.11 | +0.09 | +0.11 |
| 0.50 | +0.11 | +0.10 | +0.11 | +0.10 | +0.12 |

Reaction delay 1.50 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 |
| 0.25 | -0.02 | -0.04 | +0.09 | +0.09 | -0.04 |
| 0.30 | -0.00 | +0.08 | +0.09 | +0.09 | +0.05 |
| 0.40 | +0.11 | +0.11 | +0.11 | +0.10 | +0.11 |
| 0.50 | +0.11 | +0.11 | +0.10 | +0.10 | +0.12 |

## Grid map, R4 (settles within 10 points of the healthy walker from 60 s): robustness in points

Rows: calf strength; columns: response gain; one table per reaction delay. Negative = requirement violated (counterexample).

Reaction delay 0.35 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -10 | -10 | -10 | -10 |
| 0.25 | -41 | -10 | -3 | -10 | -10 |
| 0.30 | -37 | -18 | -9 | -6 | -55 |
| 0.40 | -19 | -17 | -5 | +1 | -43 |
| 0.50 | -16 | -11 | -9 | -4 | -34 |

Reaction delay 0.70 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -10 | -10 | -10 | -10 |
| 0.25 | -10 | -19 | -11 | -4 | -10 |
| 0.30 | -30 | -16 | -8 | -5 | -55 |
| 0.40 | -21 | -7 | -8 | -7 | -43 |
| 0.50 | -16 | -14 | +1 | +1 | -34 |

Reaction delay 1.10 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -10 | -10 | -10 | -10 |
| 0.25 | -10 | -17 | -9 | -3 | -10 |
| 0.30 | -35 | -17 | -6 | -4 | -55 |
| 0.40 | -23 | -11 | -7 | -4 | -43 |
| 0.50 | -21 | -9 | -6 | -0 | -34 |

Reaction delay 1.50 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -10 | -10 | -10 | -10 |
| 0.25 | -10 | -10 | -4 | -7 | -10 |
| 0.30 | -10 | -21 | -7 | -3 | -55 |
| 0.40 | -22 | -10 | -8 | +0 | -43 |
| 0.50 | -16 | -12 | -7 | -6 | -34 |

## Nelder-Mead refinement

| chain | start (strength, gain, delay) | runs | lowest robustness | at (strength, gain, delay) |
|---|---|---|---|---|
| nm_rho1_0 | 0.250, 0.040, 0.70 | 24 | -0.005 | 0.200, 0.041, 0.84 |
| nm_rho1_1 | 0.250, 0.020, 0.35 | 24 | -0.061 | 0.207, 0.038, 0.35 |
| nm_rho4_0 | 0.400, 0.100, 1.50 | 24 | -12.842 | 0.487, 0.088, 1.30 |
| nm_rho4_1 | 0.500, 0.070, 0.70 | 24 | -10.159 | 0.594, 0.071, 0.84 |

## Counterexamples, confirmed on seeds 11-15

Most violated: the lowest robustness found. Mildest violation: the violating input with the highest calf
strength (then the strongest, fastest response), i.e. the edge of where the system fails.

| requirement | case | input (strength, gain, delay s) | robustness (seed 0) | with feedback: falls / R4 held | without feedback: falls / R4 held |
|---|---|---|---|---|---|
| R1 | most violated | 0.207, 0.038, 0.35 | -0.061 | 3/5 / 0/5 | 5/5 / 0/5 |
| R1 | mildest violation | 0.370, 0.020, 0.35 | -0.016 | 0/5 / 0/5 | 1/5 / 0/5 |
| R4 | most violated | 0.250, 0.020, 0.35 | -40.882 | 2/5 / 0/5 | 5/5 / 0/5 |
| R4 | mildest violation | 0.633, 0.077, 0.89 | -4.545 | 0/5 / 0/5 | 0/5 / 0/5 |

R3 (never vibrates the weak foot): 0 violations in 196 runs with a weak calf and feedback (R3 does not apply to the healthy R2 runs).
