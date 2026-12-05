# CARC runs of `policies/symmetry.py`: raw output

Terminal output from the CARC runs (Discovery cluster, Slurm, `carc/bench.slurm`), copied exactly as
it was printed. Only the headings and the notes in *italics* were added. All runs: 90 s, seeds
0 4 5 6 7, sensor noise 8 N, wearer response +0.10 strength 0.35 s after a correct cue.

Two policy versions were run; the baselines (no policy) are the same for both.

- **v1**: one comparison per stride (non-overlapping step pairs), rules big / fast / slow.
- **v2** (the committed version): one comparison per step (overlapping pairs), evidence gated on
  cue + 0.35 s, recovery rules once the weak side is known.

---

## 1. Single-run check (v1), strength 0.25, seed 5, 15 s

*Run on a compute node with `MUJOCO_GL=disable`.*

```
(base) [liserena@a01-07 gait-balancer-sim]$ third_party/Kinesis/.venv/bin/python test_policy.py --policy policies/symmetry.py:SymmetryPolicy --strength 0.25 --seeds 5 --seconds 15
==============================Loaded checkpoint model: Epoch 20550==============================
policy SymmetryPolicy | weak side left | 15 s per run | results in /home1/liserena/cs513/gait-balancer-sim/bench_out/SymmetryPolicy
/home1/liserena/cs513/gait-balancer-sim/third_party/Kinesis/.venv/lib/python3.8/site-packages/numpy/core/fromnumeric.py:3440: RuntimeWarning: Mean of empty slice.
  return _methods._mean(a, axis=axis, dtype=dtype,
/home1/liserena/cs513/gait-balancer-sim/third_party/Kinesis/.venv/lib/python3.8/site-packages/numpy/core/_methods.py:189: RuntimeWarning: invalid value encountered in double_scalars
  ret = ret.dtype.type(ret / rcount)
strength 0.25 seed 5: walked   15.0 s,   19.7 m | cues 4 (wrong 0) first 3.62 | final strength 0.65 | load symmetry -45.4

Per strength level:
  0.25: fell 0/1 | mean distance   19.7 m | cues per run 4.0 (wrong 0.0) | final strength 0.65 | load symmetry -45.4
```

---

## 2. Full bench, v1: summary per level

```
(base) [liserena@a01-07 gait-balancer-sim]$ third_party/Kinesis/.venv/bin/python carc/combine.py
                         runs  fell  cues  wrong  first_cue  final_strength  symmetry  compute_ms_max
run      side  strength                                                                              
baseline left  0.25         5     5   0.0      0        NaN            0.25    -56.34            0.01
               0.30         5     5   0.0      0        NaN            0.30    -62.56            0.01
               0.40         5     0   0.0      0        NaN            0.40    -49.82            0.20
               0.50         5     1   0.0      0        NaN            0.50    -38.54            0.19
               1.00         5     0   0.0      0        NaN            1.00     -4.64            0.04
         right 0.70         5     3   0.0      0        NaN            0.70     10.76            0.02
policy   left  0.25         5     1   5.4      0       3.50            0.77    -13.06            0.60
               0.30         5     1   5.0      0       3.71            0.80    -18.88            0.09
               0.40         5     0   5.0      0       3.69            0.90     -7.94            0.12
               0.50         5     0   4.0      0       3.74            0.90     -7.80            0.08
               1.00         5     0   0.0      0        NaN            1.00     -4.64            0.10
         right 0.70         5     0   2.2      0       8.19            0.92     -1.24            0.20
```

*Columns: `fell` = runs that fell (of 5); `cues`, `first_cue` (s), `final_strength`, `symmetry`
(load symmetry over the last 15 s, `100 (L - R) / mean`, ground truth) and `compute_ms_max` are per
level, means over runs except `wrong` (sum) and `compute_ms_max` (max).*

---

## 3. v1: per-run detail at strength 0.25 and 0.3

*Each run's cues as `time,side,correct,strength_at_cue`, then the per-run summary.*

```
(base) [liserena@a01-07 gait-balancer-sim]$ for s in 0.25 0.3; do for f in bench_out/policy_left_$s/SymmetryPolicy/strength*/seed*; do echo "== $f"; grep -h "" $f/cues.csv | tail -n +2 | tr '\n' ' '; echo; done; cat bench_out/policy_left_$s/SymmetryPolicy/summary.csv | cut -d, -f1-9; done
== bench_out/policy_left_0.25/SymmetryPolicy/strength0.25/seed0
3.48,left,True,0.25 6.19,left,True,0.35 9.8,left,True,0.45 13.31,left,True,0.55 21.25,left,True,0.65 31.12,left,True,0.75 76.12,left,True,0.85 
== bench_out/policy_left_0.25/SymmetryPolicy/strength0.25/seed4
3.49,left,True,0.25 6.03,left,True,0.35 9.74,left,True,0.45 15.65,left,True,0.55 19.19,left,True,0.65 27.1,left,True,0.75 
== bench_out/policy_left_0.25/SymmetryPolicy/strength0.25/seed5
3.62,left,True,0.25 6.16,left,True,0.35 11.07,left,True,0.45 14.48,left,True,0.55 22.35,left,True,0.65 53.38,left,True,0.75 
== bench_out/policy_left_0.25/SymmetryPolicy/strength0.25/seed6
3.31,left,True,0.25 
== bench_out/policy_left_0.25/SymmetryPolicy/strength0.25/seed7
3.61,left,True,0.25 6.21,left,True,0.35 10.06,left,True,0.45 17.03,left,True,0.55 24.91,left,True,0.65 33.52,left,True,0.75 44.56,left,True,0.85 
strength,side,seed,fell,walked_s,distance_m,cues,wrong_cues,first_cue_s
0.25,left,0,False,90.0,136.1,7,0,3.48
0.25,left,4,False,90.0,136.2,6,0,3.49
0.25,left,5,False,90.0,136.8,6,0,3.62
0.25,left,6,True,3.47,3.2,1,0,3.31
0.25,left,7,False,90.0,137.2,7,0,3.61
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed0
3.52,left,True,0.3 6.16,left,True,0.4 11.92,left,True,0.5 19.78,left,True,0.6 29.82,left,True,0.7 37.49,left,True,0.8 
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed4
3.83,left,True,0.3 
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed5
3.52,left,True,0.3 6.09,left,True,0.4 9.7,left,True,0.5 17.6,left,True,0.6 25.37,left,True,0.7 54.09,left,True,0.8 
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed6
3.9,left,True,0.3 6.5,left,True,0.4 12.4,left,True,0.5 15.9,left,True,0.6 23.64,left,True,0.7 32.65,left,True,0.8 
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed7
3.79,left,True,0.3 7.53,left,True,0.4 11.19,left,True,0.5 13.59,left,True,0.6 24.76,left,True,0.7 32.4,left,True,0.8 
strength,side,seed,fell,walked_s,distance_m,cues,wrong_cues,first_cue_s
0.3,left,0,False,90.0,137.1,6,0,3.52
0.3,left,4,True,7.11,8.0,1,0,3.83
0.3,left,5,False,90.0,137.6,6,0,3.52
0.3,left,6,False,90.0,136.1,6,0,3.9
0.3,left,7,False,90.0,136.6,6,0,3.79
```

---

## 4. Baseline (no policy): per-run fall times at 0.25 and 0.3

```
(base) [liserena@a01-07 gait-balancer-sim]$ for s in 0.25 0.3; do cut -d, -f1-5 bench_out/baseline_left_$s/NoPolicy/summary.csv; done
strength,side,seed,fell,walked_s
0.25,left,0,True,19.34
0.25,left,4,True,38.21
0.25,left,5,True,16.24
0.25,left,6,True,3.47
0.25,left,7,True,16.77
strength,side,seed,fell,walked_s
0.3,left,0,True,75.71
0.3,left,4,True,42.04
0.3,left,5,True,15.54
0.3,left,6,True,51.41
0.3,left,7,True,9.51
```

---

## 5. Full bench, v2: summary per level

*Baseline rows are the same runs as in section 2; only the policy tasks were rerun
(`sbatch --array=5-9,11 carc/bench.slurm`).*

```
(base) [liserena@a01-07 gait-balancer-sim]$ third_party/Kinesis/.venv/bin/python carc/combine.py
                         runs  fell  cues  wrong  first_cue  final_strength  symmetry  compute_ms_max
run      side  strength                                                                              
baseline left  0.25         5     5   0.0      0        NaN            0.25    -56.34            0.01
               0.30         5     5   0.0      0        NaN            0.30    -62.56            0.01
               0.40         5     0   0.0      0        NaN            0.40    -49.82            0.20
               0.50         5     1   0.0      0        NaN            0.50    -38.54            0.19
               1.00         5     0   0.0      0        NaN            1.00     -4.64            0.04
         right 0.70         5     3   0.0      0        NaN            0.70     10.76            0.02
policy   left  0.25         5     1   6.0      0       3.50            0.82    -11.08            5.17
               0.30         5     1   6.2      0       3.71            0.92    -14.60            0.07
               0.40         5     0   6.0      0       3.53            1.00     -4.42            5.44
               0.50         5     0   4.8      0       3.74            0.98     -7.04            0.25
               1.00         5     0   0.0      0        NaN            1.00     -4.64            0.23
         right 0.70         5     0   2.6      0       8.66            0.96      0.20            0.81
```

---

## 6. v2: per-run detail at strength 0.25 and 0.3

*Per-run summary (columns 1-11 and 13-15 of `summary.csv`), then each run's cues at 0.3 as
`time,strength_at_cue`.*

```
strength,side,seed,fell,walked_s,distance_m,cues,wrong_cues,first_cue_s,final_strength,load_symmetry_last_15s,compute_ms_max
0.25,left,0,False,90.0,137.2,7,0,3.48,0.95,-8.0,0.204
0.25,left,4,False,90.0,138.3,8,0,3.49,1.0,-6.5,0.24
0.25,left,5,False,90.0,138.0,7,0,3.62,0.95,-7.4,5.166
0.25,left,6,True,3.47,3.2,1,0,3.31,0.25,-27.9,0.029
0.25,left,7,False,90.0,137.7,7,0,3.61,0.95,-5.6,0.152
strength,side,seed,fell,walked_s,distance_m,cues,wrong_cues,first_cue_s,final_strength,load_symmetry_last_15s,compute_ms_max
0.3,left,0,False,90.0,138.4,7,0,3.52,1.0,-5.3,0.061
0.3,left,4,True,7.57,8.6,3,0,3.83,0.6,-54.3,0.021
0.3,left,5,False,90.0,138.7,7,0,3.52,1.0,-4.0,0.049
0.3,left,6,False,90.0,138.1,7,0,3.9,1.0,-3.4,0.066
0.3,left,7,False,90.0,138.7,7,0,3.79,1.0,-6.0,0.033
```

```
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed0
3.52,0.3 4.84,0.4 6.13,0.5 7.29,0.6 10.07,0.7 11.8,0.8 16.64,0.9 
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed4
3.83,0.3 5.76,0.4 6.92,0.5 
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed5
3.52,0.3 4.78,0.4 6.17,0.5 11.75,0.6 12.9,0.7 18.44,0.8 23.37,0.9 
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed6
3.9,0.3 5.26,0.4 6.48,0.5 8.74,0.6 13.7,0.7 22.44,0.8 27.46,0.9 
== bench_out/policy_left_0.3/SymmetryPolicy/strength0.30/seed7
3.79,0.3 5.15,0.4 6.34,0.5 8.01,0.6 9.2,0.7 14.25,0.8 54.74,0.9 
```

---

## Raw files and per-run tables

*The full result files from CARC (every run's `summary.csv` and `cues.csv`, and `all_summary.csv`
per version) are in `results/carc/v1/` and `results/carc/v2/`. Per-run tables for every level,
generated from them, are in `results/carc_per_run.md`.*
