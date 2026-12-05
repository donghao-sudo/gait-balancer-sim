# What-ifs: design parameters that trade one requirement for another

Test seeds 0, 4-7, bench response (0.10 strength per correct vibration, 0.35 s delay). The system keeps
a 4-stride wait and the learned threshold c = 11.5 points; these runs only explain the trade-offs.

## Wait between vibrations (P1) vs falls (R1)

| wait (strides) | calf strength | falls | vibrations per run | final strength |
|---|---|---|---|---|
| 1 | 0.25 | 2/5 | 4.2 | 0.67 |
| 1 | 0.30 | 0/5 | 6.2 | 0.92 |
| 2 | 0.25 | 3/5 | 3.0 | 0.55 |
| 2 | 0.30 | 0/5 | 5.8 | 0.88 |
| 3 | 0.25 | 2/5 | 3.8 | 0.63 |
| 3 | 0.30 | 0/5 | 6.0 | 0.90 |
| 4 | 0.25 | 3/5 | 3.0 | 0.55 |
| 4 | 0.30 | 0/5 | 5.4 | 0.84 |

## Threshold c vs false alarms (R2) and settling (R4)

| threshold | c (points) | healthy walker: runs with a vibration (R2) | closest approach rho2 | strength 0.5: R4 held / final strength | strength 0.3: R4 held / falls |
|---|---|---|---|---|---|
| learned | 11.5 | 0/5 | +0.2 | 0/5 / 0.84 | 0/5 / 0/5 |
| tightest | 9.2 | 3/5 | -2.1 | 2/5 / 0.88 | 2/5 / 0/5 |
| 3/4 tightest | 6.9 | 5/5 | -4.4 | 4/5 / 0.94 | 3/5 / 0/5 |
| 1/2 tightest | 4.6 | 5/5 | -6.7 | 5/5 / 1.00 | 5/5 / 0/5 |
