# Version 2 (hysteresis) on the insole recordings

Same folds and start thresholds as version 1; stop threshold c_off = 0.3 x c_on (carried over from the simulator);
at most 10 vibrations per episode.

| fold | baseline | c_on | c_off |
|---|---|---|---|
| 1 | -3.8 | 18.7 | 5.6 |
| 2 | -3.7 | 11.6 | 3.5 |
| 3 | -1.2 | 15.4 | 4.6 |

## Per trial

| condition | expected | v1 passed | v2 passed | vibrations L/R per trial, v1 | vibrations L/R per trial, v2 |
|---|---|---|---|---|---|
| normal | none | 3/3 | 3/3 | 0/0, 0/0, 0/0 | 0/0, 0/0, 0/0 |
| fast | none | 2/3 | 2/3 | 0/0, 1/0, 0/0 | 0/0, 1/0, 0/0 |
| slow | none | 2/3 | 2/3 | 0/0, 1/0, 0/0 | 0/0, 1/0, 0/0 |
| left_longer | left | 3/3 | 3/3 | 2/0, 1/0, 2/0 | 2/0, 1/0, 2/0 |
| right_longer | right | 3/3 | 3/3 | 0/1, 0/2, 0/1 | 0/1, 0/2, 0/2 |
| left_heavy | left | 0/3 | 0/3 | 0/0, 0/0, 0/0 | 0/0, 0/0, 0/0 |
| right_heavy | right | 0/3 | 0/3 | 0/0, 0/0, 0/0 | 0/0, 0/0, 0/0 |

| category | trials | v1 passed | v2 passed |
|---|---|---|---|
| balanced | 9 | 7/9 | 7/9 |
| longer | 6 | 6/6 | 6/6 |
| heavy | 6 | 0/6 | 0/6 |
| **main result (balanced + longer)** | 15 | 13/15 | 13/15 |

## Per stride (strides with a full 3-stride window)

Version 1: is a formula holding (left / right / none). Version 2: which foot's episode is active (left / right / none).

| category | v1 correct | v2 correct |
|---|---|---|
| balanced | 97 % | 84 % |
| longer | 94 % | 100 % |
| heavy | 0 % | 0 % |

On the recordings the two versions differ only after a first vibration: version 2 keeps the episode open
through single strides that dip inside the start threshold. The recordings are short (6-15 strides after
warm-up) and have no wearer who responds, so the closed-loop runs are where version 2 is really tested.
