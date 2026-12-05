# Closed-loop bench runs (left calf weak from t = 0, 90 s, 5 seeds per level)

Wearer response as in the bench: a vibration of the overloaded foot (here the healthy right foot, i.e. the
bench cue 'load the left leg') restores 0.10 calf strength after 0.35 s; a vibration of the weak foot does
nothing. Requirements: R1 never falls; R2 no vibration on the healthy walker;
R3 never vibrates the weak foot; R4 from 60 s the 5-stride rolling load asymmetry stays within 10 points of
the healthy walker's value.

| setup | calf strength | falls | mean distance (m) | vibrations per run (strong / weak foot) | first vibration (s) | final strength | load asymmetry last 15 s | R1 held | R3 held | R4 held |
|---|---|---|---|---|---|---|---|---|---|---|
| no feedback | 1.00 | 0/5 | 140 | 0.0 / 0.0 | - | 1.00 | -6.2 | 5/5 | 5/5 | 5/5 |
| no feedback | 0.50 | 1/5 | 116 | 0.0 / 0.0 | - | 0.50 | -41.0 | 4/5 | 5/5 | 0/5 |
| no feedback | 0.40 | 0/5 | 122 | 0.0 / 0.0 | - | 0.40 | -50.0 | 5/5 | 5/5 | 0/5 |
| no feedback | 0.30 | 3/5 | 81 | 0.0 / 0.0 | - | 0.30 | -61.8 | 2/5 | 5/5 | 0/5 |
| no feedback | 0.25 | 5/5 | 19 | 0.0 / 0.0 | - | 0.25 | -59.6 | 0/5 | 5/5 | 0/5 |
| STL monitor | 1.00 | 0/5 | 140 | 0.0 / 0.0 | - | 1.00 | -6.2 | 5/5 | 5/5 | 5/5 |
| STL monitor | 0.50 | 0/5 | 137 | 3.4 / 0.0 | 7.6 | 0.84 | -10.7 | 5/5 | 5/5 | 0/5 |
| STL monitor | 0.40 | 0/5 | 136 | 4.6 / 0.0 | 6.5 | 0.86 | -11.7 | 5/5 | 5/5 | 1/5 |
| STL monitor | 0.30 | 0/5 | 133 | 5.4 / 0.0 | 6.9 | 0.84 | -11.6 | 5/5 | 5/5 | 0/5 |
| STL monitor | 0.25 | 3/5 | 59 | 3.0 / 0.0 | 6.9 | 0.55 | -36.1 | 2/5 | 5/5 | 0/5 |
| STL, insole threshold | 1.00 | 0/5 | 140 | 0.0 / 0.0 | - | 1.00 | -6.2 | 5/5 | 5/5 | 5/5 |
| STL, insole threshold | 0.50 | 0/5 | 136 | 2.2 / 0.0 | 13.3 | 0.72 | -17.9 | 5/5 | 5/5 | 0/5 |
| STL, insole threshold | 0.40 | 0/5 | 135 | 3.6 / 0.0 | 6.5 | 0.76 | -17.1 | 5/5 | 5/5 | 0/5 |
| STL, insole threshold | 0.30 | 0/5 | 132 | 4.2 / 0.0 | 7.2 | 0.72 | -18.1 | 5/5 | 5/5 | 0/5 |
| STL, insole threshold | 0.25 | 3/5 | 59 | 2.2 / 0.0 | 6.9 | 0.47 | -39.8 | 2/5 | 5/5 | 0/5 |

R2 (healthy walker, strength 1.0): STL monitor: 5/5 runs without vibration, closest approach rho2 min +0.2; STL, insole threshold: 5/5 runs without vibration, closest approach rho2 min +6.4

Load asymmetry is the bench's ground-truth metric, 100 (L - R) / mean of the per-step load impulse
(negative = the weak left leg carries less); the healthy walker sits near -4.
