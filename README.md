# Gait balancer: simulation validation of a feedback policy

A 3D musculoskeletal model (MyoLeg, 80 muscles, MuJoCo) walks and produces 4-channel insole force
data at 100 Hz. One calf can be made weaker, which makes the walk asymmetric and, when severe, makes
the walker fall. A **feedback policy** reads the insole data and decides when to cue the wearer and
on which leg.

[![Left: the walker walking normally. Right: the walker with a weak left calf falling.](videos/walk_vs_fall.gif)](videos/walk_vs_fall.mp4)

Left: normal walking. Right: the same walker with its left calf at 25 % strength and no feedback. The
clip shows the last seconds before the fall, which comes 22.7 s into that run. Click it for the
full-resolution video (`videos/walk_vs_fall.mp4`).

This repository is the test bench: walking model, insole model, weakness, wearer response and
ground truth. It does **not** contain a feedback policy. You plug in your own and check whether it
works.

**Preparing slides or the report?** Start with [README_PRESENTATION.md](README_PRESENTATION.md): the whole
team project in plain language, the key results, and the figures to use.

"Walking model" below always means the pretrained neural network that makes the skeleton walk.
"Policy" always means your detection / feedback logic.

**STL gait monitor.** A feedback policy for this test bench now lives in
[`stl_monitor/`](stl_monitor/): an STL runtime monitor for the insole that vibrates the overloaded
foot, evaluated on the insole recordings (`stl_monitor/data/gait_data_1/`) and in closed loop on this
test bench, with falsification. Start with [`stl_monitor/README.md`](stl_monitor/README.md), a
plain-language summary; the technical write-ups for version 1 (single threshold) and version 2
(hysteresis) are in [`stl_monitor/docs/`](stl_monitor/docs/). On macOS (Apple Silicon) use
`stl_monitor/setup_macos.sh` instead of `./setup.sh` and run with `MUJOCO_GL=cgl`.

## Setup

Linux, CPU only (no GPU needed), about 3 GB of downloads. Needs `git`, `git-lfs` and
[`uv`](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git lfs install            # once per machine, so the walking checkpoint is downloaded with the clone
git clone https://github.com/donghao-sudo/gait-balancer-sim.git && cd gait-balancer-sim
./setup.sh                 # clones Kinesis, builds its Python 3.8 environment, fetches the skeleton files
third_party/Kinesis/.venv/bin/python smoke_test.py     # 10 s walk; prints OK
```

macOS (Apple Silicon): `brew install uv git-lfs && stl_monitor/setup_macos.sh`, then run everything with
`MUJOCO_GL=cgl` (tested on an M4 Pro, macOS 15; a 90 s run takes about 50 s). Not tested on
Windows. See `THIRD_PARTY.md` for what comes from where. All commands are run
from the repository root with `third_party/Kinesis/.venv/bin/python` (written `$PY` below).

## Validation method

The policy is tested in a closed loop. Everything except the policy is fixed.

```
            +--------------------------- every 10 ms ---------------------------+
            |                                                                    |
   walking model  ->  contact forces  ->  insole model  ->  frame  ->  YOUR POLICY
   (one calf weak)    (heel / forefoot)   (adds noise)                      |
            ^                                                                | cue: None, "left" or "right"
            |                                                                v
            +---- calf strength +0.10, 0.35 s later  <----  wearer response (assumed)
```

| Part | What it does | Where |
|---|---|---|
| Walking model | Pretrained KINESIS policy walks the skeleton straight ahead. It is never retrained or changed. | `gaitsim/kinesis_walker.py` |
| Weakness | Peak force of the 8 calf muscles (plantarflexors) of one leg is multiplied by the strength level, from the start of the run. The walking model keeps commanding the muscles as if they were healthy. | `gaitsim/patient.py` |
| Insole model | Contact forces under each foot are split into heel and forefoot, averaged over 10 ms, and Gaussian noise is added (sd 8 N, about 1 % of body weight). | `gaitsim/sim.py` |
| Policy (under test) | Gets one frame every 10 ms. Returns no cue, or the leg that should take more load. | yours |
| Wearer response | A cue for the weak leg restores 0.10 of its strength after a 0.35 s reaction delay, up to full strength. A cue for the other leg is counted as wrong and changes nothing. | `gaitsim/patient.py`, `test_policy.py` |
| Fall | The run ends when the pelvis drops below 0.7 m. | Kinesis environment |
| Ground truth | Heel strikes, toe-offs and the load impulse of every step, from noise-free contact forces at the physics rate (600 Hz). The policy never sees these. | `gaitsim/truth.py` |

The wearer response is an assumption, not a measurement: a real person may respond more slowly,
less, or not at all. What the simulation can show is whether the policy detects the problem early
enough and cues the correct leg, and what follows *if* the wearer responds as assumed.

## Validation process

### 1. Write the policy

Copy `policies/template.py` and fill in `step`. A policy is any object with two methods:

```python
class MyPolicy:
    def reset(self, info):
        # called before every run; clear everything the policy remembers
        # info = {"body_weight_n": float, "dt": 0.01, "channels": [...]}
        ...

    def step(self, frame):
        # called every 10 ms
        # frame = {"Time": s, "left_forefoot": N, "left_heel": N, "right_forefoot": N, "right_heel": N}
        # return None (no cue), "left" or "right" (the leg that should take more load)
        ...
```

The policy only sees the noisy frame, one at a time, in order. It cannot look ahead.

### 2. Run the baseline without a policy

```bash
$PY test_policy.py                 # no policy: what the walker does when nobody cues
```

This is the reference every later run is compared with. It is repeatable: the same seed gives the
same run.

### 3. Run the policy at each strength level

```bash
$PY test_policy.py --policy policies/my_policy.py:MyPolicy
```

By default this runs calf strength 1.0, 0.5, 0.4, 0.3 and 0.25, five seeds each, 90 s per run (about
2 minutes of computing per run). The levels were chosen to cover three situations:

| Calf strength | Without feedback the walker... | What this level tests |
|---|---|---|
| 1.0 (healthy) | walks normally | False alarms: every cue here is wrong. |
| 0.5, 0.4 | keeps walking, but loads the weak leg clearly less | Does the policy notice the asymmetry and bring the walk back to normal? |
| 0.3, 0.25 | usually falls before the 90 s are over | Does the policy cue early enough to prevent the fall? |

Useful options: `--strength 0.25` (one level), `--seeds 0` (one run), `--seconds 60`, `--video`
(saves a 3D video of every run).

These levels are for the **left** calf, which is the default. The walking model is not symmetric:
with a weak right calf (`--side right`) it tolerates much less and falls within seconds at 0.4, before
any policy has enough data to cue.

### 4. Read the result

The script prints one line per run and a summary per strength level, and writes
`bench_out/<PolicyName>/summary.csv`.

| Column | Meaning |
|---|---|
| `fell`, `walked_s`, `distance_m` | whether and when the walker fell, and how far it got |
| `cues`, `wrong_cues` | number of cues; cues for the wrong leg, or any cue on the healthy walker |
| `first_cue_s` | time of the first cue (the weakness is present from t = 0) |
| `final_strength` | calf strength at the end; 1.0 means fully recovered |
| `load_symmetry_last_15s` | `100 (L - R) / mean` of the load impulse per step over the last 15 s, from ground truth. Negative = left leg carries less. |
| `compute_ms_mean`, `compute_ms_max` | time the policy took per frame; it must stay well below 10 ms |

Compare each strength level with the same level of the baseline. A policy is doing its job when:

- at 1.0 it gives no cues;
- at 0.5 and 0.4 the load symmetry at the end is close to the value of the healthy walker (the 1.0
  rows; the healthy walk is not exactly symmetric), with few cues and no wrong ones;
- at 0.3 and 0.25 the runs that fall in the baseline no longer fall.

Each run also saves `fsr.csv` (what the policy saw), `ground_truth.csv` and
`ground_truth_steps.csv` (true gait events and steps), `cues.csv` and `timeline.csv`. If the policy
detects heel strikes and toe-offs, `gaitsim/evaluate.py` scores them against `ground_truth.csv`.

### 5. Check that the result is not an artefact

- A policy that always answers "left" would pass the weak-left test. Check the 1.0 rows (no cues on
  the healthy walker), and run a mild weakness of the other leg, `--side right --strength 0.7`: a
  correct policy cues "right" there.
- Look at the number of cues. In this simulation every correct cue helps, so cueing all the time
  looks good here and would be useless on a person.
- Do not tune the policy on the seeds it is evaluated on. Use other seeds (`--seeds 1 9 10`) for
  tuning and keep the default five for the final check.

## Limits of this validation

- The wearer response is assumed (see above). The simulation does not show that a person will react
  to a cue.
- The policy needs a few steps of data before it can judge symmetry. If the weakness is so severe
  that the walker falls within the first seconds, no policy can help; at about 0.2 this starts to happen.
- One body (80.7 kg), one walking speed, level ground, one type of weakness (calf muscles of one leg).
- The strength levels were chosen for the left calf only (see above).
- The force channels come from simulated contacts, in newtons. A real insole gives raw sensor counts
  that can saturate; thresholds tuned here do not carry over without recalibration.
- The walking model leans its trunk back about 10 degrees.

## Changing leg muscle strength

Strength is a property of the simulated body, not of the walking model. Every muscle in the MuJoCo
model has a peak isometric force; scaling it makes the muscle weaker while the walking model keeps
sending the same commands.

```python
from gaitsim.patient import Impairment
weak = Impairment(walker, side="left")   # default group: the 8 plantarflexors (calf) of that leg
weak.set(0.5)                            # 1.0 = healthy; can be called at any time during a run

walker.set_capacity("left", 0.8)         # alternative: all 40 muscles of that leg
```

- What is scaled: `actuator_gainprm[:, 2]` and `actuator_biasprm[:, 2]` (peak force) of the chosen muscles.
- Calf group: `soleus`, `gasmed`, `gaslat`, `tibpost`, `fdl`, `fhl`, `perlong`, `perbrev`.
- A different group: `Impairment(walker, "left", muscles=("vasint", "vaslat", "vasmed", "recfem"))`.
- The low-level muscle controller keeps assuming nominal strength, so the weakness is not
  compensated automatically.

## Design decision: no separately trained "impaired gait" walking model

The original plan was to train a walking model that limps. That was dropped. The impaired walker is
the normal pretrained walking model on a body whose calf muscles were made weaker. No walking model
was trained in this project.

- A trained impaired-gait model needs reference data of impaired walking and hours to days of
  training with no guarantee of a stable gait. Scaling muscle strength needs neither.
- Strength scaling is graded and can change during a run, which the closed loop needs: the strength
  goes back up after a cue. A trained model would give one fixed gait per checkpoint.
- The asymmetry then comes from the physics of a weaker muscle, and its cause is set on purpose and
  known exactly, so the policy is tested against a known ground truth.

## The walking model

- Code: `third_party/Kinesis` (github.com/amathislab/Kinesis, BSD-3), cloned by `setup.sh`. Weights:
  the authors' `legs/target-reach` checkpoint, kept unchanged in `checkpoints/` (see `THIRD_PARTY.md`).
- It uses their "directional" task: told a heading, it walks, with no reference motion at run time.
  Kinesis normally loads its motion library at start-up, which needs the licence-gated SMPL body model;
  `gaitsim/kinesis_walker.py` skips that library because this task never reads it.
- It acts at 30 Hz. Physics runs at 600 Hz (the model was trained at 150 Hz) so that one 100 Hz
  insole frame is exactly 6 physics steps; ground-truth event times have 1.7 ms resolution.
- It outputs target muscle lengths and a PD law turns them into activations. That conversion uses the
  nominal muscle strength, so a weakened calf is not silently compensated.
- Every run starts from the same standing pose; the seed adds a small joint-velocity kick and sets
  the sensor noise. The first 3 to 4 seconds are gait initiation.
- Runs are repeatable: the same seed gives the same data whatever was simulated before it in the same
  process.

## Other files

- `outputs_kinesis/`: example recordings (insole data, ground truth, 3D videos) made with our own
  policy, which is not part of this repository. `comparison_severe_seed0.mp4` shows calf strength
  0.25 without and with feedback side by side.
- `scratch/`: exploration scripts, kept as a record. They were not cleaned up and contain paths from
  the machine they were run on.
