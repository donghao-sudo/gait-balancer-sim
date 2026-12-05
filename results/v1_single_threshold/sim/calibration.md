# Simulator calibration (healthy walker, seeds 1, 9, 10, 90 s each)

| quantity | value |
|---|---|
| heel-down asymmetry baseline | -8.8 points (per-stride sd 8.4) |
| threshold c (tightest 9.2, +25 %) | 11.5 points |
| hardware threshold (transfer check) | 17.7 points |
| healthy load asymmetry h (centre of R4) | -4.2 points (per-stride sd 5.8) |
| strides per run after warm-up | 80, 80, 80 |

Simulator step detector vs ground truth (matched within +-50 ms):

| event | found | missed | extra | error mean +- sd (ms) |
|---|---|---|---|---|
| landing | 489 | 4 | 3 | -2.3 +- 2.2 |
| foot lift | 480 | 16 | 12 | +7.3 +- 7.1 |
