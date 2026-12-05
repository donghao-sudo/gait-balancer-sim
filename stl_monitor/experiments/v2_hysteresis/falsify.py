"""Falsification of version 2 (hysteresis), with exactly the campaign used for version 1
(gaitmon/falsification.py: same inputs, grid, Nelder-Mead chains and confirmation seeds).

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v2_hysteresis/falsify.py [--workers 10]

Writes results/v2_hysteresis/sim/falsification.json, falsification_{grid,r2,chains,confirm}.csv and
falsification.md; raw runs in results/v2_hysteresis/sim/runs/falsify/ (not in git).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from gaitmon.falsification import campaign  # noqa: E402

OUT = ROOT / "results" / "v2_hysteresis" / "sim"
RUNS = OUT / "runs" / "falsify"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    cal = json.loads((OUT / "calibration.json").read_text())
    campaign(cal["monitor"], "hyst", cal["healthy_load_asymmetry"], OUT, RUNS, a.workers,
             title="Falsification of version 2 (hysteresis)")


if __name__ == "__main__":
    main()
