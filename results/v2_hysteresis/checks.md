# Version 2 (hysteresis): rtamt cross-checks

245 monitor traces (21 hardware replays, 224 closed-loop simulator runs; 15723 strides, 297 episodes) re-evaluated with rtamt. 52 runs that fell before one 3-stride window have nothing to check.

| check | result |
|---|---|
| start / stop robustness, rtamt vs monitor | 61422 values, largest difference 9.1e-06 (CSV rounding) |
| episode state (not phi_off) since phi_on, rtamt vs monitor | 0 mismatching strides |
| P1 no chattering (no vibration within 4 strides of another) | held on 245 / 245 traces |
| P2 vibrates a foot only during that foot's episode | held on 245 / 245 traces |
| P3 during an episode, once the wait is over and below the cap, it vibrates | held on 245 / 245 traces |
| P4 never both feet | held on 245 / 245 traces |
| P5 never vibrates a foot whose stop formula holds | held on 245 / 245 traces |
| P6 at most 10 vibrations per episode | held on 245 / 245 traces |
| R1 robustness, rtamt vs run log (311 simulator runs) | largest difference 5.0e-06 m |
| R4 robustness, rtamt vs run log | largest difference 4.9e-05 points |
