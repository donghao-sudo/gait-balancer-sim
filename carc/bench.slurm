#!/bin/bash
# Runs the policy bench on CARC as a Slurm array: one task per (policy, side, strength), 5 seeds each.
#   mkdir -p carc/logs && sbatch carc/bench.slurm      (from the repository root; Slurm needs the log folder to exist)
# Results: bench_out/<tag>/<Policy>/summary.csv, then:  python3 carc/combine.py
#SBATCH --job-name=gait-bench
#SBATCH --array=0-11
#SBATCH --cpus-per-task=2
#SBATCH --mem=6G
#SBATCH --time=01:30:00
#SBATCH --output=carc/logs/%x_%a.out
# Add the partition/account you normally use, e.g.:
##SBATCH --partition=main
##SBATCH --account=<your_project_account>

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export MUJOCO_GL=disable                     # no rendering needed; EGL headless is not available on CARC nodes
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1   # one run is single-threaded; avoids oversubscribing the node
PY=third_party/Kinesis/.venv/bin/python
POL=policies/symmetry.py:SymmetryPolicy

#        policy  side  strength
TASKS=( "none    left  1.0"  "none    left  0.5"  "none    left  0.4"  "none    left  0.3"  "none    left  0.25"
        "$POL    left  1.0"  "$POL    left  0.5"  "$POL    left  0.4"  "$POL    left  0.3"  "$POL    left  0.25"
        "none    right 0.7"  "$POL    right 0.7" )
read -r policy side strength <<< "${TASKS[$SLURM_ARRAY_TASK_ID]}"
tag="$( [ "$policy" = none ] && echo baseline || echo policy )_${side}_${strength}"
echo "task $SLURM_ARRAY_TASK_ID: $tag on $(hostname)"
$PY test_policy.py --policy "$policy" --side "$side" --strength "$strength" --out "bench_out/$tag"
