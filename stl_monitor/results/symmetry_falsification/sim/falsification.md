# Falsification of the load-symmetry policy

240 closed-loop runs of 90 s. Inputs searched: left calf strength (0.2, 1.0), wearer response gain (0.02, 0.1) (strength restored per correct vibration), reaction delay (0.35, 1.5) s, seed.

## R2: the healthy walker

20 healthy runs (seeds 100-119): 1 with a vibration (R2 violated), each a single vibration in 90 s. Lowest rho2 = -1.0 points (negative = it vibrated); per-run values in falsification_r2.csv.

## Grid map, R1 (never falls): robustness = lowest pelvis height - 0.7 m

Rows: calf strength; columns: response gain; one table per reaction delay. Negative = requirement violated (counterexample).

Reaction delay 0.35 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | +0.06 | +0.06 | +0.06 | +0.06 | -0.00 |
| 0.25 | +0.10 | +0.10 | +0.10 | +0.10 | -0.03 |
| 0.30 | +0.08 | +0.08 | +0.08 | +0.08 | -0.00 |
| 0.40 | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 |
| 0.50 | +0.11 | +0.09 | +0.10 | +0.11 | +0.10 |

Reaction delay 0.70 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | +0.06 | +0.06 | +0.06 | +0.06 | -0.00 |
| 0.25 | +0.08 | +0.09 | +0.09 | +0.09 | -0.03 |
| 0.30 | +0.08 | +0.08 | +0.08 | +0.08 | -0.00 |
| 0.40 | +0.10 | +0.10 | +0.11 | +0.11 | +0.10 |
| 0.50 | +0.09 | +0.10 | +0.10 | +0.10 | +0.10 |

Reaction delay 1.10 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.03 | +0.06 | +0.06 | +0.06 | -0.00 |
| 0.25 | +0.08 | +0.09 | +0.10 | +0.09 | -0.03 |
| 0.30 | +0.08 | +0.08 | +0.08 | +0.08 | -0.00 |
| 0.40 | +0.11 | +0.09 | +0.10 | +0.10 | +0.10 |
| 0.50 | +0.11 | +0.10 | +0.11 | +0.10 | +0.10 |

Reaction delay 1.50 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -0.03 | +0.06 | +0.06 | +0.06 | -0.00 |
| 0.25 | +0.07 | +0.09 | +0.11 | +0.10 | -0.03 |
| 0.30 | +0.08 | +0.08 | +0.08 | +0.08 | -0.00 |
| 0.40 | +0.10 | +0.11 | +0.10 | +0.10 | +0.10 |
| 0.50 | +0.10 | +0.11 | +0.10 | +0.10 | +0.10 |

## Grid map, R4 (settles within 10 points of the healthy walker from 60 s): robustness in points

Rows: calf strength; columns: response gain; one table per reaction delay. Negative = requirement violated (counterexample).

Reaction delay 0.35 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -6 | +1 | +6 | +2 | -10 |
| 0.25 | -5 | +0 | +2 | +5 | -10 |
| 0.30 | -4 | +3 | +5 | +5 | -10 |
| 0.40 | -4 | +3 | +2 | +6 | -45 |
| 0.50 | -2 | +2 | +1 | +4 | -31 |

Reaction delay 0.70 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -5 | +3 | +0 | +6 | -10 |
| 0.25 | -5 | +1 | +4 | +2 | -10 |
| 0.30 | -0 | -1 | +3 | +5 | -10 |
| 0.40 | -3 | +3 | +4 | +2 | -45 |
| 0.50 | -3 | +5 | +7 | +2 | -31 |

Reaction delay 1.10 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | +0 | +2 | +3 | -10 |
| 0.25 | -6 | -5 | +3 | +4 | -10 |
| 0.30 | -4 | +5 | +2 | +1 | -10 |
| 0.40 | -2 | +2 | +2 | +4 | -45 |
| 0.50 | +1 | +4 | +3 | +4 | -31 |

Reaction delay 1.50 s

| strength \ gain | 0.02 | 0.04 | 0.07 | 0.10 | no feedback |
|---|---|---|---|---|---|
| 0.20 | -10 | -1 | +4 | +5 | -10 |
| 0.25 | -8 | +1 | +6 | +5 | -10 |
| 0.30 | -3 | +1 | +1 | +5 | -10 |
| 0.40 | -5 | +3 | +3 | +2 | -45 |
| 0.50 | -8 | +5 | +4 | +5 | -31 |

## Nelder-Mead refinement

| chain | start (strength, gain, delay) | runs | lowest robustness | at (strength, gain, delay) |
|---|---|---|---|---|
| nm_rho1_0 | 0.200, 0.020, 0.70 | 24 | -0.010 | 0.320, 0.020, 0.70 |
| nm_rho1_1 | 0.200, 0.040, 0.70 | 24 | -0.074 | 0.200, 0.046, 0.77 |
| nm_rho4_0 | 0.250, 0.040, 0.35 | 23 | -2.513 | 0.370, 0.040, 0.35 |
| nm_rho4_1 | 0.200, 0.040, 1.10 | 24 | -10.000 | 0.200, 0.032, 0.86 |

## Counterexamples, confirmed on seeds 11-15

Most violated: the lowest robustness found. Mildest violation: the violating input with the highest calf
strength (then the strongest, fastest response), i.e. the edge of where the system fails.

| requirement | case | input (strength, gain, delay s) | robustness (seed 0) | with feedback: falls / R4 held | without feedback: falls / R4 held |
|---|---|---|---|---|---|
| R1 | most violated | 0.200, 0.046, 0.77 | -0.074 | 4/5 / 1/5 | 5/5 / 0/5 |
| R1 | mildest violation | 0.320, 0.020, 0.70 | -0.010 | 0/5 / 0/5 | 3/5 / 0/5 |
| R4 | most violated | 0.200, 0.038, 0.92 | -10.000 | 2/5 / 2/5 | 5/5 / 0/5 |
| R4 | mildest violation | 0.500, 0.020, 0.35 | -1.941 | 0/5 / 0/5 | 0/5 / 0/5 |

R3 (never vibrates the weak foot): 1 violations in 195 runs with a weak calf and feedback (R3 does not apply to the healthy R2 runs).

## Scoring note (load-symmetry policy)

R1 and R4 are scored from the simulator's ground truth, exactly as for the STL monitor. The load-symmetry
policy has no vibration log and no robustness for its decision, so R2 and R3 come from the bench's cue log:
a "vibration" above is a cue, R2's rho2 is -1 if a healthy walk got any cue and +1 otherwise (not a margin in
points), and R3 counts cues for the strong leg. R4's healthy reference is the same as in the team comparison.
