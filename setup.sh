#!/usr/bin/env bash
# One-time setup for the natural-gait ("kinesis") walker. Linux, CPU only, about 3 GB of downloads.
#   ./setup.sh               # kinesis walker (what the results in outputs_kinesis/ use)
#   ./setup.sh --with-deprl  # also the older forefoot-gait walker (separate Python 3.10 environment)
set -euo pipefail
cd "$(dirname "$0")"
command -v uv >/dev/null || { echo "uv is required: https://docs.astral.sh/uv/getting-started/installation/"; exit 1; }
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

# 2. Its Python 3.8 environment. Three pins in Kinesis' requirements.txt do not install or run
#    on a current machine and are replaced: chumpy and clip are not needed for walking;
#    PyOpenGL 3.1.0 has no EGL device support (needed for headless rendering); wandb 0.12 needs
#    sentry-sdk < 2 and protobuf < 4.
uv venv --python 3.8 "$K/.venv"
grep -vE '^(chumpy|clip|PyOpenGL|#)' "$K/requirements.txt" > "$K/.requirements.filtered.txt"
uv pip install --python "$K/.venv/bin/python" -r "$K/.requirements.filtered.txt" \
  huggingface_hub "sentry-sdk<2" "protobuf<4" "PyOpenGL==3.1.7" imageio imageio-ffmpeg pillow
uv pip install --python "$K/.venv/bin/python" "torch==1.13.1+cpu" --extra-index-url https://download.pytorch.org/whl/cpu

# 3. Model files: skeleton XML and meshes come from the authors' Hugging Face dataset;
#    the walking checkpoint is the copy stored in this repository (Git LFS).
(cd "$K" && .venv/bin/python src/utils/download_assets.py --branch kinesis-2.0)
if [ "$(wc -c < "$CKPT")" -lt 1000000 ]; then
  echo "checkpoint is a Git LFS pointer, fetching it"; git lfs pull
fi
mkdir -p "$K/data/trained_models/legs/target-reach"
cp "$CKPT" "$K/data/trained_models/legs/target-reach/model.pth"

# 4. Optional: the older DEP-RL walker
if [ "${1:-}" = "--with-deprl" ]; then
  uv venv --python 3.10 .venv
  uv pip install --python .venv/bin/python "myosuite==2.5.0" deprl scipy pandas matplotlib imageio imageio-ffmpeg
fi

echo
echo "Setup done. Check it with:  $K/.venv/bin/python smoke_test.py"
