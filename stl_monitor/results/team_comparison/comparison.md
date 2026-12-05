# The team's feedback policies, side by side

Same computer, same seeds, same measures; every run through the test bench's own loop. Weak left calf at
0.5, 0.4, 0.3 and 0.25 of full strength (20 walks per policy), 90 s each.

| measure | No feedback | STL monitor v1 | STL monitor v2 | Load-symmetry policy |
|---|---|---|---|---|
| falls (of 20 weak-leg walks) | 9 | 3 | 3 | 0 |
| walk settles back near normal (of 20) | 0 | 1 | 13 | 20 |
| first cue, seconds after the start | - | 7.0 | 7.0 | 3.8 |
| strength of the weak leg at the end | 0.36 | 0.77 | 0.87 | 0.99 |
| cues per walk | 0.0 | 4.1 | 5.3 | 6.5 |
| cues for the wrong leg | 0 | 0 | 0 | 0 |
| healthy walks with a (false) cue | 0 of 5 | 3 of 25 | 2 of 25 | 0 of 25 |
| weak RIGHT calf 0.7: falls / settles (of 5) | 0 / 0 | 0 / 4 | 0 / 5 | 0 / 4 |
| weak RIGHT calf 0.7: cues for the wrong leg | 0 | 0 | 0 | 0 |

"Settles" = from 60 s on, the 5-stride average load balance stays within 10 points of a healthy walker (-4.3).
Healthy walks: 5 bench seeds plus 20 extra seeds (100-119).

Not shown here because only the STL monitor has them: results on the real insole recordings (13 of 15 correct)
and the falsification campaign (stl_monitor/docs/). The load-symmetry policy needs force in newtons and has not
been run on the real insole, whose sensors give raw counts.
