# 3D musculoskeletal gait simulation with closed-loop balance feedback

An 80-muscle MyoLeg model walks in MuJoCo and produces 4-channel plantar force data at 100 Hz. A
streaming detector finds foot contacts, a balance controller compares left/right loading, and its
cues are fed back to a simulated patient whose left calf is weak.

Two walking policies are supported. Both drive the same skeleton, so the force channels, ground
truth, detector, controller and evaluation code are shared.

| walker | policy | gait | results in |
|---|---|---|---|
| `kinesis` (default) | pretrained KINESIS policy, trained by imitating human motion capture | normal walk, heel carries about a third of the load | `outputs_kinesis/` |
| `deprl` | pretrained DEP-RL baseline from MyoSuite | forefoot bounce, heel never loads | `outputs/` |

## Setup

Linux, CPU only (no GPU needed), about 3 GB of downloads. Needs `git`, `git-lfs` and
[`uv`](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git lfs install            # once per machine, so the walking checkpoint is downloaded with the clone
git clone <this repository> && cd <its folder>
./setup.sh                 # clones Kinesis, builds its Python 3.8 environment, fetches the skeleton files
third_party/Kinesis/.venv/bin/python smoke_test.py     # 10 s walk; prints OK
```

`./setup.sh --with-deprl` also builds the environment for the older forefoot-gait walker.
Not tested on macOS or Windows. See `THIRD_PARTY.md` for what comes from where.

## Run

All commands are run from the repository root.

```bash
PY=third_party/Kinesis/.venv/bin/python

# natural gait
$PY run_scenarios.py --walker kinesis          # 4 scenarios x 5 seeds, about 2 min per run
$PY make_report.py --out outputs_kinesis       # summary.md, metrics.json, figures
$PY make_comparison.py --pair progressive      # with / without feedback, side by side

# original forefoot gait (needs ./setup.sh --with-deprl)
.venv/bin/python run_scenarios.py --walker deprl
.venv/bin/python make_report.py --out outputs
```

`run_scenarios.py` takes `--scenarios`, `--seeds`, `--video-seeds` and `--style skeleton|mannequin`.
Scenarios are independent, so they can be started as separate processes to run in parallel.

## Outputs

`<results>/<scenario>/seed<k>/`

| file | content |
|---|---|
| `fsr.csv` | `Time,left_forefoot,left_heel,right_forefoot,right_heel` in newtons, 100 Hz, with sensor noise |
| `ground_truth.csv` | `Time,side,event` (HS / TO) from noise-free contact forces at the physics rate |
| `ground_truth_steps.csv` | one row per complete stance |
| `detected_events.csv`, `detected_steps.csv` | what the streaming detector reported, with decision time |
| `strides.csv`, `cues.csv`, `responses.csv` | symmetry index per stride, cues, patient responses |
| `timeline.csv` | per frame: calf strength, filtered loads, compute time |
| `video.mp4` | 3D render (bones and muscles) plus symmetry timeline, seed 0 only |

`summary.md`, `metrics.json`, `config.json`, `calibration.json` and four figures sit in the results folder.

## Scenarios

| name | left calf strength | feedback |
|---|---|---|
| `healthy` | 1.0 | delivered (none expected) |
| `open_loop` | 0.5 from the start | cues logged, not delivered |
| `closed_loop` | 0.5 from the start | delivered |
| `sudden` | 1.0, drops to 0.5 at 20 s | delivered |

Two more scenarios exist only for the with/without-feedback comparison video and are not part of
the pooled report: `progressive_open` and `progressive_closed`. From 5 s on, the left calf loses
0.015 strength per second. Without feedback the `kinesis` walker fell in all five runs, 60 to 67 s in,
when calf strength had dropped to 0.04-0.15.

```bash
$PY run_scenarios.py --walker kinesis --scenarios progressive_open progressive_closed
$PY make_comparison.py --pair progressive   # side-by-side video
$PY make_comparison.py                      # same for open_loop vs closed_loop
```

## How it works

- **Force channels** (`gaitsim/sim.py`): contact forces are read at every physics step and split by
  contact position along the foot. Heel = calcaneus contacts behind 9 cm; forefoot = the rest plus toes.
- **Ground truth** (`gaitsim/truth.py`): a foot is in contact above 20 N; contact losses shorter than
  100 ms inside a stance are bounces and are merged.
- **Detector** (`gaitsim/controller.py`): causal 12 Hz low-pass, on at 5 % body weight, off below 3 %
  for 80 ms. A stance counts only after the foot has been seen unloaded (no half step at start-up).
- **Balance controller**: pairs each step once with the other foot's step (consumed flag), computes the
  load-impulse symmetry index `100 (L - R) / mean`, skips two warm-up strides, and cues when the mean of
  the last few fresh strides deviates from the calibrated reference by more than a threshold.
- **Impairment and patient** (`gaitsim/patient.py`): left plantarflexor peak force is scaled. Each
  delivered cue restores 0.10 after a 0.35 s reaction delay. This response is an assumption.

Calibration and tuning use seeds 1, 9, 10; evaluation uses seeds 0, 4, 5, 6, 7.

## Connecting detection / feedback logic to the walking model

The walking model and the logic only meet through one data frame and one cue. Per 10 ms step:

```
walker.step()  ->  frame  ->  sensor.read(frame)  ->  detector.process(frame)  ->  steps
                                                       balance.update(step, t)  ->  cue or None
                                                       patient.receive(cue, t)  ->  changes muscle strength later
```

| Object | Call | Gives |
|---|---|---|
| walker (`KinesisWalker` or `MyoWalker`) | `reset(seed)`, then `step()` once per 10 ms | `frame`: dict with `Time` (s) and `left_forefoot`, `left_heel`, `right_forefoot`, `right_heel` (N, noise-free) |
| | `body_weight_n`, `dt`, `time`, `fallen` | body weight in N, 0.01 s, seconds since reset, whether it has fallen |
| | `substep_log()` | noise-free forces at the physics rate, used for ground truth |
| `FSRSensor` | `read(frame)` | same frame with sensor noise, what the logic is allowed to see |
| detector (`StreamingGaitDetector`) | `process(frame)` | list of steps finished on this frame; each step has `side`, `hs_time`, `to_time`, `stance_s`, `peak_bw`, `impulse_bws` |
| balance (`BalanceController`) | `update(step, now)` | `None`, or a cue dict with `time`, `deviation`, `underloaded_side`, `action` (`SHIFT_WEIGHT_LEFT` / `SHIFT_WEIGHT_RIGHT`) |
| patient (`AdaptivePatient`) | `receive(cue, now)`, `update(now)` | applies the assumed response to the cue |

To test different logic, replace `detector` and `balance` with objects that take the same frame and
return a cue; the walker, sensor, ground truth and scoring do not change. Minimal loop (this is what
`run_scenarios.py` does, without the logging):

```python
from gaitsim.kinesis_walker import KinesisWalker
from gaitsim.sim import FSRSensor
from gaitsim.controller import StreamingGaitDetector, BalanceController, BalanceConfig
from gaitsim.patient import Impairment, AdaptivePatient

walker = KinesisWalker()                       # the walking model
walker.reset(seed=0)
sensor = FSRSensor(noise_n=8.0, seed=0)        # insole model
weak = Impairment(walker, side="left")         # left calf muscles
weak.set(0.5)                                  # 50 % strength
patient = AdaptivePatient(weak, reaction_delay_s=0.35, gain=0.10)

detector = StreamingGaitDetector(walker.body_weight_n)                              # logic, part 1
balance = BalanceController(BalanceConfig(ref_si=-4.9, threshold=10.0, window=3))   # logic, part 2

for k in range(3000):                          # 30 s at 100 Hz
    now = k * walker.dt
    patient.update(now)                        # apply any response that is due
    frame = sensor.read(walker.step())
    for step in detector.process(frame):       # usually empty
        cue = balance.update(step, frame["Time"])
        if cue is not None:
            patient.receive(cue, frame["Time"])
    if walker.fallen:
        break
```

Run it from the repository root with `third_party/Kinesis/.venv/bin/python`. With these settings
the cues come at about 7.0, 11.9, 16.3, 22.9 and 27.4 s, after which the calf is back at full strength.

## Changing leg muscle strength

Strength is a property of the simulated body, not of the walking policy. Every muscle in the MuJoCo
model has a peak isometric force; scaling it makes the muscle weaker while the policy keeps sending
the same commands.

```python
from gaitsim.patient import Impairment
weak = Impairment(walker, side="left")   # default group: the 8 plantarflexors (calf) of that leg
weak.set(0.5)                            # 1.0 = healthy; can be called at any time during a run

walker.set_capacity("left", 0.8)         # alternative: all 40 muscles of that leg
```

- What is scaled: `actuator_gainprm[:, 2]` and `actuator_biasprm[:, 2]` (peak force) of the chosen muscles.
- Calf group: `soleus`, `gasmed`, `gaslat`, `tibpost`, `fdl`, `fhl`, `perlong`, `perbrev`.
- A different group: `Impairment(walker, "left", muscles=("vasint", "vaslat", "vasmed", "recfem"))`.
- With the `kinesis` walker the low-level muscle controller keeps assuming nominal strength, so the
  weakness is not compensated automatically.

Effect of left calf strength on the `kinesis` walker (load-impulse symmetry index, tuning seeds 1 and 9,
40 s each):

| Left calf strength | 1.0 | 0.9 | 0.8 | 0.7 | 0.6 | 0.5 | 0.4 | 0.3 |
|---|---|---|---|---|---|---|---|---|
| Symmetry index | -5 | -8 | -14 | -19 | -29 | -37 | -52 | -64; fell after 25 s in one of the two runs |

Scaling the whole left leg instead gives -11 at 0.9, -17 at 0.8, -19 at 0.7, -26 at 0.6 (one of the two
runs fell after 33 s), and a fall within 10 s at 0.5.

## Design decision: no separately trained "impaired gait" policy

The original plan was to train a walking policy that limps (or one that takes a loading target as a
command). That was dropped. The impaired walker is the normal pretrained policy on a body whose leg
muscles were made weaker. No policy was trained in this project.

Reasons:

- A trained impaired-gait policy needs reference data of impaired walking and hours to days of
  training with no guarantee of a stable gait. Scaling muscle strength needs neither.
- Strength scaling is graded and can change during a run, which the scenarios need: fixed weakness,
  a sudden drop, progressive weakening, and recovery after a cue. A trained policy would give one
  fixed gait per checkpoint.
- The asymmetry then comes from the physics of a weaker muscle, and its size is known and repeatable
  (table above), so the detector can be tested against a cause that was set on purpose.
- The response to a cue would be an assumption either way; with strength scaling it is one number.

What this choice does not give: a policy that has learned to walk with a weak leg. The pretrained
policy keeps commanding the muscles as if they were healthy, and at about 0.3 calf strength or less it
sooner or later falls.

## The `kinesis` walker

- Code: `third_party/Kinesis` (github.com/amathislab/Kinesis, BSD-3), cloned by `setup.sh`. Weights:
  the authors' `legs/target-reach` checkpoint, kept unchanged in `checkpoints/` (see `THIRD_PARTY.md`).
- It uses their "directional" policy: told a heading, it walks, with no reference motion at run time.
  Kinesis normally loads its motion library at start-up, which needs the licence-gated SMPL body model;
  `gaitsim/kinesis_walker.py` skips that library because this task never reads it.
- The policy acts at 30 Hz. Physics runs at 600 Hz (the policy was trained at 150 Hz) so that one
  100 Hz FSR frame is exactly 6 physics steps; ground-truth event times have 1.7 ms resolution.
- The policy outputs target muscle lengths and a PD law turns them into activations. That conversion
  uses the nominal muscle strength, so a weakened calf is not silently compensated.
- Every run starts from the same standing pose; the seed adds a small joint-velocity kick and sets
  the sensor noise. The first 3 to 4 seconds are gait initiation.
- Balance settings for this gait: 3-stride mean, threshold 10 points.
- Runs are repeatable: the same seed gives the same data whatever was simulated before it in the same
  process. `KinesisWalker.reset()` clears the muscle activations and walking goal that Kinesis' own
  reset keeps, and the policy runs in evaluation mode so its observation normaliser stays fixed.

## The `deprl` walker

- `myosuite==2.5.0`, `mujoco==3.1.2`, `deprl==0.5.0`; physics 1 kHz, policy 100 Hz. Do not upgrade
  myosuite: on 3.1.0 the same policy falls within 10 s in 7 of 10 starts.
- It lands on the forefoot (heel channels near zero) and its normal gait is asymmetric: left load
  impulse is about 39 % higher than right. 7 of 20 random initial states fall within 1.5 s.
- Balance settings for this gait: 5-stride mean, threshold 12 points.
- No light, training-free tweak (ankle springs, excitation biases, strength ratios) made it land on
  the heel without falling; see `scratch/heel1.py` to `heel3.py`.

`scratch/` holds the exploration and tuning scripts behind these statements. They are kept as a record,
were not cleaned up, and contain paths from the machine they were run on.
