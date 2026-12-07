#!/bin/bash
# Falsification of the load-symmetry policy on CARC: one node, 10 worker processes (about 240 runs of 90 s).
#   mkdir -p carc/logs && sbatch carc/falsify_symmetry.slurm      (from the repository root)
# Results: stl_monitor/results/symmetry_falsification/sim/falsification.{md,json} and falsification_*.csv.
# Finished runs are kept in .../sim/runs/falsify/, so if the job stops, submit it again: it resumes.
#SBATCH --job-name=falsify-sym
#SBATCH --cpus-per-task=10
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=carc/logs/%x_%j.out
# Add the partition/account you normally use, e.g.:
##SBATCH --partition=main
##SBATCH --account=<your_project_account>

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export MUJOCO_GL=disable                     # no rendering needed; EGL headless is not available on CARC nodes
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1   # each worker is single-threaded; avoids oversubscribing the node
PY=third_party/Kinesis/.venv/bin/python
echo "falsify-sym on $(hostname), $(nproc) cpus, started $(date)"
$PY stl_monitor/experiments/symmetry_falsification/falsify.py --workers "${SLURM_CPUS_PER_TASK:-10}"
echo "finished $(date)"
