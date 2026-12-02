# Third-party components

Nothing below was written or trained in this project.

| Component | Used for | Source | License | In this repository? |
|---|---|---|---|---|
| KINESIS code | walking policy and its environment | https://github.com/amathislab/Kinesis (commit `bfee51d`) | BSD-3-Clause | no, cloned by `setup.sh` |
| KINESIS `legs/target-reach` checkpoint | the walking policy weights | https://huggingface.co/amathislab/kinesis-models | BSD-3-Clause-Clear | yes, `checkpoints/` (Git LFS) |
| KINESIS assets (MyoLeg XML, meshes, initial poses) | the skeleton model | https://huggingface.co/datasets/amathislab/kinesis-assets (branch `kinesis-2.0`) | MIT | no, downloaded by `setup.sh` |
| MuJoCo | physics | https://github.com/google-deepmind/mujoco | Apache-2.0 | no, installed by `setup.sh` |
