#!/usr/bin/env bash
# Environment for the offline STL / LTL cross-checks (stl_monitor/gaitmon/checks.py) with rtamt, the STL monitoring
# library used in CSCI 513 (same commit as the course mini-projects). It is separate from the Kinesis
# environment because rtamt pins antlr4-python3-runtime 4.5 and Kinesis' Hydra config needs 4.9.
#   stl_monitor/setup_checks.sh        # Linux or macOS, needs uv
set -euo pipefail
cd "$(dirname "$0")/.."   # repository root
command -v uv >/dev/null || { echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/"; exit 1; }
V=third_party/rtamt-venv
RTAMT=git+https://github.com/nickovic/rtamt.git@ba2bc2d8a48d5c6bbd836904b7e421fb26d7e384
mkdir -p third_party
uv venv --allow-existing --python 3.8 "$V"
uv pip install --python "$V/bin/python" "rtamt @ $RTAMT" "numpy==1.21.6" "pandas==2.0.3"
echo "rtamt environment ready: $V/bin/python"
