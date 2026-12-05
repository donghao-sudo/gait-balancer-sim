# rtamt cross-checks

237 monitor traces of the system (21 hardware replays, 216 closed-loop simulator runs; 15428 strides) re-evaluated with rtamt (course pin, discrete-time STL), each against the thresholds and wait it ran with. 54 runs that fell before completing one 3-stride window have nothing to check.

| check | result |
|---|---|
| phi_L / phi_R robustness, rtamt vs hand-written monitor | 43550 values compared, largest difference 9.6e-06 points (CSV rounding) |
| P1 no chattering (no vibration within the wait of another) | held on 237 / 237 traces |
| P2 justified (vibrates a foot only while its formula holds) | held on 237 / 237 traces |
| P3 responsive (formula holds and the wait is over -> vibrates) | held on 237 / 237 traces |
| P4 never both feet | held on 237 / 237 traces |
| P1-P4 on the what-if runs (other waits and thresholds), against their own settings | held on 96 / 96 traces |
| R1 robustness, rtamt vs run log (419 simulator runs) | largest difference 5.0e-06 m |
| R4 robustness, rtamt vs run log | largest difference 5.0e-05 points |
