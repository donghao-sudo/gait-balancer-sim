# Project summary: the balance-feedback insole

*Plain language, no background needed. This is the one page to read first. The technical write-ups are
linked at the end.*

## In one sentence

This work is the decision-making part of our insole: it notices when someone is putting too much weight
on one foot and buzzes that foot so they ease off it.

## The problem

When one leg is weak or sore, people quietly lean on the other leg. Walking lopsided like that causes
problems over time. Our insole has four pressure sensors (under the heel and the ball of each foot),
and the goal is to catch the lopsided walking and nudge the person back to walking evenly.

## What was built: a "policy"

In this project, a **policy** is the plug-in piece of logic that makes the decisions. Every 10
milliseconds it reads the insole and answers one of three things: **no buzz**, **buzz the left foot**,
or **buzz the right foot**. The original developer's test bench was made to plug a policy in and test
it; this policy plugs straight in.

What kind of policy it is:

- **Rule-based, not AI.** The rules were written by hand. Only a few threshold numbers were learned, from
  normal walking. There's no neural network. (A machine-learning model was tested as a comparison; see
  "Why not machine learning?" below.)
- **Feedback.** Its buzz changes how the person walks, which changes what the sensors read next.
- **It has memory.** It remembers the last few steps, how long since the last buzz, and so on.
  Technically that's a small "state machine".
- **On or off.** It either buzzes or it doesn't, like a thermostat switching the heating on or off.

## How it decides when to buzz

1. **Find every step:** when each foot lands and when it lifts.
2. **Compare the feet:** how long the left heel stays on the ground against the right heel. The foot
   that stays down longer is carrying more weight.
3. **Compare with the person's normal walk**, because nobody walks perfectly evenly.
4. **Buzz only if it's clearly lopsided three step-pairs in a row** (one odd step is ignored), then wait
   about 5 seconds before buzzing again.

**Why timing and not pressure?** The pressure readings were expected to be the signal, but our recordings
showed they mostly reflect how the insole sits in the shoe, not how much weight is on the foot. Timing turned out to
be the reliable signal.

## How it was tested

1. **Our real recordings:** 21 walks (normal, fast, slow, staying longer on one foot, carrying a weight
   on one side), played back as if they were happening live.
2. **A walking robot in a simulator:** a simulated skeleton that walks on its own. One of its calf
   muscles was made weak so it limps and sometimes falls, and the buzz is allowed to help it recover. The simulator
   assumes the "person" responds to a buzz.
3. **Trying to break it on purpose:** hundreds of simulated walks with different amounts of weakness
   and slower or weaker reactions to the buzz, hunting for the situations where it fails. In our
   course this is called *falsification*.
4. **Double-checking** every result with the course's rule-checking tool (rtamt).

## The story: version 1, then version 2

There are **two policies**, but they're two versions of the same idea. They share everything (how
steps are found, what is measured, when buzzing *starts*, every test) except one thing: **when buzzing
stops**.

### Version 1: one setting for start and stop

- **What went well:** on our real recordings it got 13 of 15 right on normal walks and "staying longer
  on one foot" walks. In the simulator the limping robot fell much less (with the calf at 30 %
  strength, falls went from 3 in 5 to 0 in 5), and it never buzzed the wrong foot.
- **What breaking it revealed:** it stopped buzzing too early. The weak leg got back to only about
  85 % strength, so the walk stayed a bit lopsided. It also occasionally buzzed a healthy walker by
  mistake (3 in 20 tests).
- **Why:** a single setting decided both when to start and when to stop. Lower it, and it keeps going
  until the walk is even but also buzzes healthy people. Raise it, and healthy people are left alone
  but it stops too early. No single value does both jobs.

### Version 2: separate "start" and "stop" levels

- **The fix:** works like a thermostat that turns the heating on at 18 degrees and off at 21, instead of
  flicking on and off at 20. It *starts* at the same point as version 1, then *keeps going* (about
  every 5 seconds, at most 10 times) until the walk is properly back to normal.
- **What happened:**

| | version 1 | version 2 |
|---|---|---|
| real recordings: right on normal and "longer on one foot" walks | 13 of 15 | 13 of 15 |
| simulator: the walk ends up back near normal | 1 of 20 | **13 of 20** |
| simulator: strength of the weak leg at the end (it started at 25-50 %) | about 77 % | about 87 % |
| simulator: falls (with no buzzing at all: 9 of 20) | 3 of 20 | 3 of 20 |
| buzzes per walk | about 4 | about 5 |
| false buzz on a healthy walker | 3 of 20 | 2 of 20 |
| buzzed the weak foot by mistake | never | once in 195 tests |

**Which one is "the" policy?** Version 2 is the final one. Version 1 is the baseline that shows *why*
version 2 was needed: it was built, pushed until it broke, the exact cause was found, and version 2
fixed that.

## Why not machine learning?

A machine-learning model was tested too, as a comparison: a logistic regression, a standard model that
learns to sort examples into groups from labelled data. It ran on the same real recordings with the
same test split, and it even got an advantage: it learned from labelled examples of lopsided walking,
which the rules never saw.

| on our real recordings | rules (version 1 and 2) | machine learning |
|---|---|---|
| right on normal and "longer on one foot" walks | **13 of 15** | 11 of 15 |
| even walks left alone (no false buzz) | **7 of 9** | 5 of 9 |
| "longer on one foot" walks, correct foot | 6 of 6 | 6 of 6 |
| carrying a weight on one side caught | 0 of 6 | **4 of 6** |

It caught more of the carried-weight walks, but it buzzed normal walks more often and did worse on the
main task. It was only tried on the recordings, not in the simulator. Why the rules were the better
choice here:

- **Too little data for machine learning.** 21 short walks from one person; a model trained on that
  mostly learns that person's quirks and how the insole happened to sit that day.
- **The rules work on things they never saw.** The same rule handled the simulator's weak-leg robot, a
  kind of lopsided walking the recordings never contained.
- **The rules can be checked.** Every safety rule (never buzz both feet, never buzz twice in a row, and
  so on) was checked on hundreds of runs. That is much harder with a learned model, and checking is
  exactly what our course grades.
- **Easy to explain, and tiny.** It can say why it buzzed, and it is small enough for the insole's chip.
- **Not guesswork.** The thresholds were still learned from data (from normal walking).

Machine learning could be worth revisiting with many more people and walking sessions, ideally running
inside the rules so they still act as a safety check.

Full numbers: [`results/v2_hysteresis/comparison.md`](results/v2_hysteresis/comparison.md).

## What still isn't solved

- **Rare false buzzes on a healthy walker.** Version 2 didn't change how buzzing starts, so this stayed
  the same. It also caused the one mistake above: after version 2 fully healed the weak leg, a random
  lopsided moment made it buzz that leg once. Fixing false buzzes is the next step.
- **Extremely weak legs.** If the leg is so weak the robot falls in the first few seconds, there isn't
  enough time to notice and help.
- **Carrying a weight on one side** can't be detected with our current insole (a sensor limit, not a
  logic one).

## Honest limits

- The real-data results come from one person and 21 short walks: a good sign, not proof.
- In the simulator, how a person reacts to a buzz is an assumption.
- It hasn't been tried live on a person with vibration motors yet; everything was replayed or simulated.

## The 30-second version

> "This project built the feedback policy for our insole: it detects when someone puts too much weight
> on one foot and buzzes that foot. It was tested on our real recordings and on a simulated walking
> robot with a weak leg, and deliberately pushed until it broke. Version 1 stopped helping too early
> because one setting controlled both starting and stopping, so version 2 uses separate start and stop
> levels, like a thermostat. That fixed it: 13 of 20 simulated walks recovered to near normal, against
> 1 of 20 before. A machine-learning model was also tested as a comparison and did not do better. Rare
> false alarms are the next thing to fix."

## Where things are

Everything from this work is in this folder, `stl_monitor/`; the rest of the repository is the
original developer's test bench (the walking simulator and `test_policy.py`). Paths below are relative
to this folder.

| what | where |
|---|---|
| this summary | `README.md` |
| version 1, full technical details | [`docs/v1_single_threshold.md`](docs/v1_single_threshold.md) |
| version 2, full details (why it was needed, how it went) | [`docs/v2_hysteresis.md`](docs/v2_hysteresis.md) |
| side-by-side numbers | [`results/v2_hysteresis/comparison.md`](results/v2_hysteresis/comparison.md) |
| all of the team's policies compared (with the load-symmetry policy) | [`results/team_comparison/comparison.md`](results/team_comparison/comparison.md) |
| demo video (simulated walker without and with buzzing) | `results/v1_single_threshold/demo_s0.25_seed4.mp4` |
| charts | `results/v1_single_threshold/figures/`, `results/v2_hysteresis/figures/` |
| the code | `gaitmon/` (`monitor.py` is version 1, `hysteresis.py` is version 2) |
| the scripts that produced every result | `experiments/v1_single_threshold/`, `experiments/v2_hysteresis/` |
| automatic tests of the code | `tests/` |
| our insole recordings | `data/gait_data_1/` |
| setup on a Mac, and the rule-checking tool | `setup_macos.sh`, `setup_checks.sh` |
| plugging a policy into the test bench (run from the repository root) | `test_policy.py --policy stl_monitor/gaitmon/sim_bridge.py:HysteresisPolicy` (version 2) or `:STLPolicy` (version 1) |

## Words you might hear

- **Policy:** the decision-making logic: sensor readings in, "buzz or not, which foot" out.
- **Machine learning / logistic regression:** a model that learns its own decision rule from labelled
  examples instead of having it written by hand. Used here only as a comparison.
- **Threshold:** how lopsided the walk has to be before the insole reacts.
- **Hysteresis:** separate on and off levels, like a thermostat. Version 2's idea.
- **STL (Signal Temporal Logic):** a precise way to write rules over time, like "for the last 3 steps
  the left foot stayed down longer than normal". A topic from our course.
- **Robustness:** how far a rule is from being broken. Positive means it holds with room to spare.
- **Falsification:** deliberately searching for the situations where the system fails.
