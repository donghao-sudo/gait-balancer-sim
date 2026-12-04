# Hardware results: STL monitor on the insole recordings

Real recordings replayed sample by sample (no look-ahead). 3 folds by trial number: fit on trials
1-2 / 1-3 / 2-3 of the balanced conditions, test on the remaining trial of every condition.

## Step detection (generated trials, exact labels)

| event | labelled | found | missed | extra | timing error mean +- sd (ms) |
|---|---|---|---|---|---|
| landing (heel strike) | 1400 | 1366 (98 %) | 34 | 24 | -5.4 +- 26.5 |
| foot lift (toe-off) | 1400 | 1270 (91 %) | 130 | 99 | -43.8 +- 25.5 |

Matched within +-150 ms. Landing error is after subtracting the 59 ms definition offset (labels mark where the heel starts rising). Heel lift vs labelled toe-off: -43.2 +- 85.6 ms.

## Learned parameters per fold

| fold | baseline | c_left | c_right | tightest left / right | windows |
|---|---|---|---|---|---|
| 1 | -3.8 | 18.7 | 18.7 | 15.0 / 0.8 | 45 |
| 2 | -3.7 | 11.6 | 11.6 | 9.3 / 0.9 | 38 |
| 3 | -1.2 | 15.4 | 15.4 | 12.3 / -0.9 | 41 |
| all trials | -3.0 | 17.7 | 17.7 | 14.1 / 1.7 | 62 |

Thresholds are in points of heel-down asymmetry, 100 (L - R) / mean(L, R), around the baseline, and include the 25 % margin fixed in advance. One threshold serves both feet (see the last section).

## Per trial (main result)

Pass: balanced walking gets no vibration; an imbalanced trial gets at least one vibration on the overloaded foot and none on the other.

| condition | expected | STL monitor: passed | vibrations L / R per trial | first vibration (stride) | logistic regression: passed |
|---|---|---|---|---|---|
| normal | none | 3/3 | 0/0, 0/0, 0/0 | -, -, - | 2/3 |
| fast | none | 2/3 | 0/0, 1/0, 0/0 | -, 6, - | 1/3 |
| slow | none | 2/3 | 0/0, 1/0, 0/0 | -, 5, - | 2/3 |
| left_longer | left | 3/3 | 2/0, 1/0, 2/0 | 5, 5, 5 | 3/3 |
| right_longer | right | 3/3 | 0/1, 0/2, 0/1 | 5, 5, 5 | 3/3 |
| left_heavy | left | 0/3 | 0/0, 0/0, 0/0 | -, -, - | 1/3 |
| right_heavy | right | 0/3 | 0/0, 0/0, 0/0 | -, -, - | 3/3 |

| category | trials | STL monitor passed | logistic regression passed |
|---|---|---|---|
| balanced (normal, fast, slow) | 9 | 7/9 | 5/9 |
| longer stance (main) | 6 | 6/6 | 6/6 |
| carried weight (hard) | 6 | 0/6 | 4/6 |
| **main result (balanced + longer)** | 15 | 13/15 | 11/15 |

## Per stride (strides with a full 3-stride window)

| category | strides | STL verdict correct | logistic regression correct |
|---|---|---|---|
| balanced | 62 | 97 % | 89 % |
| longer | 34 | 94 % | 100 % |
| heavy | 36 | 0 % | 19 % |
| left_heavy | 17 | 0 % | 12 % |
| right_heavy | 19 | 0 % | 26 % |

The logistic regression is supervised on every training condition, heavy and longer included, so it
sees labelled imbalance the STL monitor never sees. It is a comparison only and is not part of the system.
Its per-trial result uses the same cue state machine (4-stride wait) on its per-stride verdicts.

## Why one threshold for both feet

Fitting c_left and c_right separately (the first plan) leaves the right side unconstrained: the balanced
training trials lean positive (fast and slow sit above the normal baseline), so almost no 3-stride window
lies entirely below the baseline and the tightest c_right collapses to about 0. This is visible from the
training data alone. With one threshold, 'balanced' means |d| <= c, mined the same way.

| fold | two-sided c_left | two-sided c_right |
|---|---|---|
| 1 | 18.7 | 1.0 |
| 2 | 11.6 | 1.1 |
| 3 | 15.4 | 0.0 |

| category | trials | one threshold (default) passed | two-sided passed |
|---|---|---|---|
| balanced | 9 | 7/9 | 6/9 |
| longer | 6 | 6/6 | 6/6 |
| heavy | 6 | 0/6 | 1/6 |

