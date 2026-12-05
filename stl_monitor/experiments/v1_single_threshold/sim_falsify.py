"""Falsification of version 1 (single threshold) in closed loop.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v1_single_threshold/sim_falsify.py [--workers 10]

The campaign itself (inputs searched, grid, Nelder-Mead chains, confirmation runs) lives in
gaitmon/falsification.py so every version of the monitor is falsified the same way.
Writes results/v1_single_threshold/sim/falsification.json, falsification_{grid,r2,chains,confirm}.csv
and falsification.md; raw runs in results/v1_single_threshold/sim/runs/falsify/ (not in git).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from gaitmon.falsification import campaign  # noqa: E402

OUT = ROOT / "results" / "v1_single_threshold" / "sim"
RUNS = OUT / "runs" / "falsify"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    cal = json.loads((OUT / "calibration.json").read_text())
    campaign(cal["monitor"], "stl", cal["healthy_load_asymmetry"], OUT, RUNS, a.workers)


if __name__ == "__main__":
    main()
