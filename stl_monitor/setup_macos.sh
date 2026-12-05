#!/usr/bin/env bash
# One-time setup for the walker on macOS (Apple Silicon). The Linux setup is ../setup.sh; this script
# leaves it untouched and differs from it in four places:
#   1. it uses Kinesis' own macos_requirements.txt (no warp-lang, which has no macOS build);
#   2. it installs plain torch==1.13.1 from PyPI (the "+cpu" build exists only for Linux/Windows);
#   3. it also runs stl_monitor/setup_checks.sh, which builds the separate rtamt environment used by the offline
#      STL checks (rtamt's parser runtime conflicts with the one Kinesis' Hydra config needs);
#   4. MuJoCo has no EGL on macOS: run everything with MUJOCO_GL=cgl (the gaitmon scripts set it).
#
#   brew install uv git-lfs     # once
#   stl_monitor/setup_macos.sh
#   MUJOCO_GL=cgl third_party/Kinesis/.venv/bin/python smoke_test.py
set -euo pipefail
cd "$(dirname "$0")/.."   # repository root
[ "$(uname)" = "Darwin" ] || { echo "this script is for macOS; use ./setup.sh on Linux"; exit 1; }
command -v uv >/dev/null || { echo "uv is required: brew install uv"; exit 1; }
command -v git >/dev/null || { echo "git is required"; exit 1; }

K=third_party/Kinesis
KINESIS_COMMIT=bfee51db8207c6f494a278acc04094b59f3d4fad   # the version this project was tested with
CKPT=checkpoints/kinesis_legs_target_reach/model.pth

# 1. Kinesis source (BSD-3) at the tested commit
if [ ! -d "$K/.git" ]; then
  mkdir -p third_party
  git clone https://github.com/amathislab/Kinesis.git "$K"
fi
git -C "$K" checkout -q "$KINESIS_COMMIT"

# 2. Python 3.8 environment. chumpy and clip are not needed for walking; PyOpenGL 3.1.0 is replaced
#    as in setup.sh; torch is installed separately at the same version as on Linux.
uv venv --allow-existing --python 3.8 "$K/.venv"
grep -vE '^(chumpy|clip|PyOpenGL|torch|#)' "$K/macos_requirements.txt" > "$K/.requirements.macos.filtered.txt"
uv pip install --python "$K/.venv/bin/python" -r "$K/.requirements.macos.filtered.txt" \
  huggingface_hub "sentry-sdk<2" "protobuf<4" "PyOpenGL==3.1.7" imageio imageio-ffmpeg pillow "torch==1.13.1"

# 3. Model files: skeleton XML and meshes from the authors' Hugging Face dataset; the walking
#    checkpoint is the copy stored in this repository (Git LFS).
(cd "$K" && .venv/bin/python src/utils/download_assets.py --branch kinesis-2.0)
if [ "$(wc -c < "$CKPT")" -lt 1000000 ]; then
  echo "checkpoint is a Git LFS pointer, fetching it"; git lfs pull
fi
mkdir -p "$K/data/trained_models/legs/target-reach"
cp "$CKPT" "$K/data/trained_models/legs/target-reach/model.pth"

# 4. Separate environment for the rtamt cross-checks of the STL monitor
stl_monitor/setup_checks.sh

echo
echo "Setup done. Check it with:  MUJOCO_GL=cgl $K/.venv/bin/python smoke_test.py"
