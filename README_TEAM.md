# What I worked on: the insole's balance-feedback brain

*A plain-language summary for the team. No background needed. The technical write-ups are linked at
the end if you want the details.*

## The idea

Our insole has four pressure sensors: under the heel and the ball of each foot. I wrote the part that
**watches those sensors while someone walks, notices when one foot is doing more of the work, and
buzzes that foot** so the person shifts some weight off it.

## How it decides when to buzz

1. **It finds every step**: the moment each foot lands and the moment it lifts.
2. **It compares the two feet**: how long the left heel stays on the ground against the right heel.
   In an even walk they're about the same; if one foot stays down much longer, it's carrying more.
3. **It compares against that person's normal walk**, because nobody walks perfectly evenly.
4. **It only buzzes when three left-right step pairs in a row are clearly lopsided**, so one odd step
   doesn't set it off. Then it waits about 5 seconds before buzzing again.

**Why timing and not pressure?** I expected to use the pressure readings, but our recordings showed
they mostly reflect how the insole happens to sit in the shoe, not how much weight is on the foot.
How long each foot stays down turned out to be the reliable signal.

## How I tested it

1. **Our real recordings** (21 walks: normal, fast, slow, staying longer on one foot, and carrying a
   weight on one side). I played them back through the program as if they were happening live.
2. **A simulated walking skeleton.** The original developer's simulator has a skeleton that walks
   on its own. I made one of its calf muscles weak so it limps, and let a buzz help it recover (the
   simulator assumes the "person" responds to a buzz).
3. **Trying to break it on purpose** ("falsification"): hundreds of simulated walks with different
   amounts of weakness and slower or weaker responses to the buzz, searching for the situations where
   it fails.
4. **Double-checking** every result with the course's rule-checking tool (rtamt).

## Version 1: one threshold

- **Real recordings:** it got 13 of 15 right on normal walking and "staying longer on one foot"
  (no buzz on even walks, the correct foot on uneven ones). It never caught "carrying a weight on one
  side": our sensors can't tell the difference, which is a hardware limit worth knowing.
- **Simulator:** the limping skeleton fell much less often. With the calf at 30 % strength, falls went
  from 3 of 5 to 0 of 5 (at 25 % it still saved 2 of 5), and it never buzzed the wrong foot.
- **The catch:** it stopped buzzing too early. The weak leg recovered to only about 85 %, so the walk
  stayed a bit lopsided. It also gave a healthy walker a single false buzz in 3 of 20 tests.
- **Why:** one number decided both when to **start** and when to **stop** buzzing. Make it lower and
  it keeps going until the walk is even, but it also buzzes healthy people. Make it higher and it
  leaves healthy people alone, but stops too early.

## Version 2: separate "start" and "stop" levels

This works like a thermostat that turns the heating on at 18 degrees and off at 21, instead of
flicking on and off at 20.

- It **starts** buzzing at the same point as version 1, so healthy walkers are treated the same.
- It **keeps going** (about every 5 seconds, at most 10 times) until the walk is genuinely back to
  normal, then stops.

**How it went:**

| | version 1 | version 2 |
|---|---|---|
| real recordings: correct on normal and "longer on one foot" walks | 13 of 15 | 13 of 15 |
| simulator: the walk ends up back near normal | 1 of 20 | **13 of 20** |
| simulator: strength of the weak leg at the end (it started at 25-50 %) | about 77 % | about 87 % |
| simulator: falls (without any buzzing: 9 of 20) | 3 of 20 | 3 of 20 |
| buzzes per walk | about 4 | about 5 |
| buzzed the weak foot by mistake | never | once in 195 tests (see below) |
| trying to break it: the walk ends up near normal, where the walker doesn't fall | 4 of 48 | **16 of 48** |
| trying to break it: a false buzz on a healthy walker | 3 of 20 | 2 of 20 |

**In short:** version 2 fixes the "stops too early" problem at the cost of about one extra buzz per
walk. It doesn't fix the rare false buzz on a healthy walker (a different part of the design), and
neither version can save a walker whose leg is so weak it falls within the first few seconds.

Trying to break version 2 also turned up one new failure. Once it had fully healed the weak leg, a
random lopsided moment in the (now healthy) walk made it buzz that leg once. It's the same "false
buzz" problem showing up in a new place, and it's the next thing to fix.

## What it can't do (honest limits)

- It can't detect carrying a weight on one side with our current insole.
- The real-data results come from one person and 21 short walks, so they're a good sign, not proof.
- In the simulator, how a person reacts to a buzz is an assumption.
- It hasn't been tried live on a person with vibration motors yet; everything was replayed or simulated.

## Where things are

| what | where |
|---|---|
| this overview | `README_TEAM.md` |
| version 1, full details | [`STL_MONITOR.md`](STL_MONITOR.md) |
| version 2, full details (why it was needed, how it went) | [`STL_MONITOR_V2.md`](STL_MONITOR_V2.md) |
| side-by-side numbers | [`results/v2_hysteresis/comparison.md`](results/v2_hysteresis/comparison.md) |
| demo video (simulated walker without and with buzzing) | `results/v1_single_threshold/demo_s0.25_seed4.mp4` |
| charts | `results/v1_single_threshold/figures/`, `results/v2_hysteresis/figures/` |
| the code | `gaitmon/` (`monitor.py` is version 1, `hysteresis.py` is version 2) |
| our insole recordings | `gait_data_1/` |

## Words you might hear

- **STL (Signal Temporal Logic):** a precise way to write rules over time, like "for the last 3
  steps, the left foot stayed down longer than normal". A topic from our course.
- **Robustness:** how far a rule is from being broken. Positive means it holds with room to spare.
- **Falsification:** deliberately searching for the situations where the system fails.
- **Hysteresis:** separate on and off levels, like a thermostat.
- **Threshold:** how lopsided the walk has to be before the insole reacts.
