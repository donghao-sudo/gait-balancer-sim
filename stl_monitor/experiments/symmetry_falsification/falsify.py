"""Falsification of the load-symmetry policy (policies/symmetry.py, unchanged), with exactly the campaign
used for both versions of the STL monitor (gaitmon/falsification.py: same inputs, grid, Nelder-Mead chains
and confirmation seeds), so the three policies are stress-tested the same way.

    MUJOCO_GL=disable third_party/Kinesis/.venv/bin/python stl_monitor/experiments/symmetry_falsification/falsify.py [--workers 10]

R4 uses the same healthy reference as the team comparison (version 2's 10-walk calibration value, -4.3), so
its numbers line up with stl_monitor/results/team_comparison/.

Scoring note: R1 and R4 come from the simulator's ground truth, exactly as for the STL monitor. The policy has
no vibration log or robustness of its own, so R2 and R3 are scored from the bench's cue log (see
gaitmon/simrun.run_one): rho2 / rho3 are Boolean, +1 held / -1 violated.

Writes stl_monitor/results/symmetry_falsification/sim/falsification.json, falsification.md and
falsification_{grid,r2,chains,confirm}.csv; raw runs in .../sim/runs/falsify/ (not in git). Finished runs
are kept, so an interrupted job can simply be started again.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]  # stl_monitor/
sys.path.insert(0, str(ROOT))

from gaitmon.falsification import campaign  # noqa: E402

OUT = ROOT / "results" / "symmetry_falsification" / "sim"
RUNS = OUT / "runs" / "falsify"
HEALTHY_FROM = ROOT / "results" / "v2_hysteresis" / "sim" / "calibration.json"

NOTE = """
## Scoring note (load-symmetry policy)

R1 and R4 are scored from the simulator's ground truth, exactly as for the STL monitor. The load-symmetry
policy has no vibration log and no robustness for its decision, so R2 and R3 come from the bench's cue log:
a "vibration" above is a cue, R2's rho2 is -1 if a healthy walk got any cue and +1 otherwise (not a margin in
points), and R3 counts cues for the strong leg. R4's healthy reference is the same as in the team comparison.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    healthy = json.loads(HEALTHY_FROM.read_text())["healthy_load_asymmetry"]
    print(f"load-symmetry falsification | healthy reference {healthy:+.2f} | {a.workers} workers | runs in {RUNS}", flush=True)
    campaign({}, "symmetry", healthy, OUT, RUNS, a.workers, title="Falsification of the load-symmetry policy")
    md = OUT / "falsification.md"
    md.write_text(md.read_text() + NOTE)


if __name__ == "__main__":
    main()
