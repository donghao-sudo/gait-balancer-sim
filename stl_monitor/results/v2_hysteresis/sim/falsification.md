# Falsification of version 2 (hysteresis)

240 closed-loop runs of 90 s. Inputs searched: left calf strength (0.2, 1.0), wearer response gain (0.02, 0.1) (strength restored per correct vibration), reaction delay (0.35, 1.5) s, seed.

## R2: the healthy walker

20 healthy runs (seeds 100-119): 2 with a vibration (R2 violated), each a single vibration in 90 s. Lowest rho2 = -1.0 points (negative = it vibrated); per-run values in falsification_r2.csv.

## Grid map, R1 (never falls): robustness = lowest pelvis height - 0.7 m

Rows: calf strength; columns: response gain; one table per reaction delay. Negative = requirement violated (counterexample).

Reaction delay 0.35 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 |
| 0.25 | +0.07 | -0.03 | +0.08 | -0.01 | -0.04 |
| 0.30 | +0.09 | +0.09 | +0.09 | +0.09 | +0.05 |
| 0.40 | +0.10 | +0.10 | +0.10 | +0.10 | +0.11 |
| 0.50 | +0.09 | +0.11 | +0.11 | +0.10 | +0.12 |

Reaction delay 0.70 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 |
| 0.25 | -0.00 | +0.04 | +0.09 | +0.09 | -0.04 |
| 0.30 | +0.09 | +0.08 | +0.09 | +0.09 | +0.05 |
| 0.40 | +0.10 | +0.10 | +0.10 | +0.10 | +0.11 |
| 0.50 | +0.10 | +0.10 | +0.11 | +0.09 | +0.12 |

Reaction delay 1.10 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 |
| 0.25 | -0.05 | +0.07 | +0.09 | +0.09 | -0.04 |
| 0.30 | +0.09 | +0.09 | +0.09 | +0.09 | +0.05 |
| 0.40 | +0.11 | +0.10 | +0.10 | +0.10 | +0.11 |
| 0.50 | +0.10 | +0.10 | +0.11 | +0.10 | +0.12 |

Reaction delay 1.50 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 |
| 0.25 | -0.02 | -0.04 | +0.09 | +0.09 | -0.04 |
| 0.30 | -0.00 | +0.08 | +0.09 | +0.09 | +0.05 |
| 0.40 | +0.11 | +0.11 | +0.10 | +0.11 | +0.11 |
| 0.50 | +0.11 | +0.11 | +0.10 | +0.10 | +0.12 |

## Grid map, R4 (settles within 10 points of the healthy walker from 60 s): robustness in points

Rows: calf strength; columns: response gain; one table per reaction delay. Negative = requirement violated (counterexample).

Reaction delay 0.35 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -10 | -10 | -10 | -10 |
| 0.25 | -38 | -10 | +3 | -10 | -10 |
| 0.30 | -36 | -9 | +4 | -0 | -55 |
| 0.40 | -16 | -4 | -1 | +5 | -43 |
| 0.50 | -12 | +1 | -7 | -1 | -34 |

Reaction delay 0.70 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -10 | -10 | -10 | -10 |
| 0.25 | -10 | -21 | +1 | +1 | -10 |
| 0.30 | -30 | -13 | -8 | +4 | -55 |
| 0.40 | -19 | -4 | +0 | +3 | -43 |
| 0.50 | -9 | +0 | -13 | +3 | -34 |

Reaction delay 1.10 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -10 | -10 | -10 | -10 |
| 0.25 | -10 | -19 | -3 | -0 | -10 |
| 0.30 | -35 | -14 | +2 | +5 | -55 |
| 0.40 | -25 | -6 | +4 | -4 | -43 |
| 0.50 | -9 | -2 | +3 | +5 | -34 |

Reaction delay 1.50 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -10 | -10 | -10 | -10 |
| 0.25 | -10 | -10 | -3 | -6 | -10 |
| 0.30 | -10 | -11 | -6 | +5 | -55 |
| 0.40 | -21 | -4 | -1 | +6 | -43 |
| 0.50 | -11 | -3 | -2 | +4 | -34 |

## Nelder-Mead refinement

| chain | start (strength, gain, delay) | runs | lowest robustness | at (strength, gain, delay) |
|---|---|---|---|---|
| nm_rho1_0 | 0.250, 0.040, 0.70 | 24 | -0.005 | 0.200, 0.041, 0.84 |
| nm_rho1_1 | 0.250, 0.020, 0.35 | 23 | -0.035 | 0.266, 0.029, 0.35 |
| nm_rho4_0 | 0.400, 0.070, 0.70 | 24 | -10.000 | 0.280, 0.056, 0.76 |
| nm_rho4_1 | 0.500, 0.040, 0.70 | 24 | -10.303 | 0.540, 0.034, 0.84 |

## Counterexamples, confirmed on seeds 11-15

Most violated: the lowest robustness found. Mildest violation: the violating input with the highest calf
strength (then the strongest, fastest response), i.e. the edge of where the system fails.

| requirement | case | input (strength, gain, delay s) | robustness (seed 0) | with feedback: falls / R4 held | without feedback: falls / R4 held |
|---|---|---|---|---|---|
| R1 | most violated | 0.250, 0.020, 1.10 | -0.052 | 2/5 / 0/5 | 5/5 / 0/5 |
| R1 | mildest violation | 0.300, 0.020, 1.50 | -0.005 | 2/5 / 0/5 | 3/5 / 0/5 |
| R4 | most violated | 0.250, 0.020, 0.35 | -38.369 | 2/5 / 0/5 | 5/5 / 0/5 |
| R4 | mildest violation | 0.633, 0.032, 0.89 | -6.956 | 0/5 / 1/5 | 0/5 / 0/5 |

R3 (never vibrates the weak foot): 1 violations in 195 runs with a weak calf and feedback (R3 does not apply to the healthy R2 runs).
