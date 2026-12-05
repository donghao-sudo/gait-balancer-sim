# Presentation guide: the balance-feedback insole

*For anyone preparing the slides or the report, with no background in the simulator or the
feedback policies. Everything needed is on this page: what the project is, who built what, the key
results, a suggested slide deck and report outline, the figures to use, and what not to overclaim.*

---

## 1. The project in three sentences

People with a weak or sore leg shift their weight onto the other leg, and walking lopsided causes
problems over time. Our insole has four pressure sensors (heel and ball of each foot), and a
**feedback policy** watches them while the person walks and **buzzes a foot** to nudge them back to
walking evenly. The team built the insole, recorded real walks with it, built a **simulator** in which a
virtual person with a weak leg can be tested safely, and built and compared **two feedback policies**.

## 2. The pieces and who built them

| piece | what it is | built by | where |
|---|---|---|---|
| Insole and recordings | 4 pressure sensors on a small ESP32 board, read 50 times per second; 21 real walks of one participant in 7 styles (normal, fast, slow, staying longer on one foot, carrying a weight on one side), plus 70 computer-generated walks with exact step labels | the insole team | `stl_monitor/data/gait_data_1/` |
| Simulator test bench | a 3D walking skeleton with 80 muscles (MuJoCo physics, a pretrained walking model). One calf can be made weak so it limps or falls; a simulated insole reports the foot forces; a buzz is assumed to restore some strength. A plug-in "policy" decides when to buzz | repository owner (GitHub: donghao-sudo) | `gaitsim/`, `test_policy.py` |
| Load-symmetry policy | compares the **load** (force over time) under each foot step by step and cues the leg that carries too little | Serena Li | `policies/symmetry.py` |
| STL monitor policy (versions 1 and 2) | compares **how long each heel stays down**, written as formal rules (Signal Temporal Logic); tested on the real recordings and by deliberately trying to break it | Mohammed Arif | `stl_monitor/` |

A **policy** is the decision-making part: sensor readings in, "no buzz / left foot / right foot" out.
Both policies are rule-based, not machine learning.

## 3. How it works, in one picture

```
 insole sensors ─▶ find each step ─▶ compare left and right ─▶ policy decides ─▶ buzz a foot
   (4 sensors)     (landing, lift)    (against the person's      (wait for clear        │
                                       normal walk)              evidence first)        ▼
                                                                          person shifts weight
                                                         (in the simulator: the weak leg gets stronger)
```

## 4. Key results (slide-ready)

**From the real insole recordings**
- The pressure readings mostly reflect how the insole sits in the shoe, not how much weight is on the
  foot; the heel sensors simply max out whenever the foot is down. **How long each foot stays on the
  ground** is the reliable signal.
- The STL monitor was right on **13 of 15** walks (normal walks left alone; the correct foot buzzed when
  the person stayed longer on one foot). It could not detect carrying a weight on one side (**0 of 6**):
  the sensors can't see it.
- A machine-learning model (logistic regression) tested on the same walks did worse on the main task
  (**11 of 15**), although it caught 4 of 6 carried-weight walks.

**From the simulator** (same computer, same seeds; weak left calf at 25-50 % strength, 20 walks each)

| | no feedback | STL monitor v1 | STL monitor v2 | load-symmetry |
|---|---|---|---|---|
| falls (of 20) | 9 | 3 | 3 | **0** |
| walk settles back near normal (of 20) | 0 | 1 | 13 | **20** |
| first buzz, seconds after the start | - | 7.0 | 7.0 | **3.8** |
| strength of the weak leg at the end | 0.36 | 0.77 | 0.87 | **0.99** |
| healthy walks with a false buzz | - | 3 of 25 | 2 of 25 | **0 of 25** |
| buzzes for the wrong leg | - | 0 | 0 | 0 |
| weak RIGHT leg check: walks that settle (of 5) | 0 | 4 | **5** | 4 |

![policies compared](stl_monitor/results/team_comparison/fig_team_comparison.png)

**What the numbers say, in plain words**
- **Feedback helps a lot.** Without it, 9 of 20 limping walks end in a fall and none recover; with
  either policy, few or none fall and most recover.
- **In the simulator, the load-symmetry policy is the strongest**: it reacts about twice as fast and
  every walk recovered.
- **The STL monitor is the one tested on the real insole**, and its rules are formally checked. Its
  version 2 fixed version 1's main flaw (see below).
- **No policy ever buzzed the wrong leg.**

**The STL monitor's version 1 to version 2 story** (good for a "design iteration" slide)
1. Version 1 used one threshold to decide both when to start and when to stop buzzing.
2. Deliberately trying to break it (falsification, hundreds of simulated walks) showed it stopped too
   early: the weak leg recovered to only about 85 %.
3. The cause: a threshold low enough to keep going also buzzes healthy people; one high enough to
   leave them alone stops too early. No single value does both.
4. Version 2 uses separate start and stop levels, like a thermostat (on at 18 degrees, off at 21). The
   walk then settled in 13 of 20 runs instead of 1 of 20.

## 5. Suggested slides

| # | slide | content | visual |
|---|---|---|---|
| 1 | Title | Balance-feedback insole: detecting lopsided walking and nudging it back | photo of the insole, if available |
| 2 | Problem | people favour the stronger leg; lopsided walking causes problems; goal: notice it and give gentle feedback | simple icon or photo |
| 3 | Our insole | 4 pressure sensors, ESP32, 50 readings per second; 21 recorded walks in 7 styles | `stl_monitor/data/gait_data_1/real_vs_generated.png` |
| 4 | What the data taught us | pressure mostly reflects how the insole sits; timing (how long each foot stays down) is reliable | `stl_monitor/results/v1_single_threshold/figures/fig_hw_separation.png` |
| 5 | Testing safely: the simulator | virtual walker, weak calf, simulated insole, assumed response to a buzz | `stl_monitor/results/v1_single_threshold/demo_s0.25_seed4.mp4` (video) |
| 6 | Policy A: load symmetry | compares load step by step, acts fast on big differences, keeps cueing until the walk is back to normal | the pipeline picture above |
| 7 | Policy B: STL monitor | heel timing, formal rules (STL), learned thresholds; checked automatically with the course tool rtamt | `stl_monitor/results/v2_hysteresis/figures/fig_v2_closed_loop.png` |
| 8 | Trying to break it | falsification: hundreds of walks with weaker legs and slower reactions, searching for failures | `stl_monitor/results/v2_hysteresis/figures/fig_v2_falsification.png` |
| 9 | Design iteration | version 1 stopped too early; thermostat-style version 2 fixed it (1 of 20 to 13 of 20 recovered) | `stl_monitor/results/v2_hysteresis/figures/fig_v2_bench.png` |
| 10 | Results compared | the table in section 4 | `stl_monitor/results/team_comparison/fig_team_comparison.png` |
| 11 | Why rules, not machine learning | too little data (one person, 21 walks); a tested ML model did worse; rules can be checked and explained | numbers from section 4 |
| 12 | Limits and next steps | see section 8 | - |

## 6. Suggested report outline

| section | content | source |
|---|---|---|
| Introduction | problem, goal, the insole | section 1 above |
| Hardware and data | sensors, recordings, what the data showed (pressure vs timing) | `stl_monitor/data/gait_data_1/README.md`, `stl_monitor/docs/v1_single_threshold.md` ("How it works") |
| Simulation test bench | walker, weakness, simulated insole, assumed response | `README.md` (repository root) |
| Requirements | the system must never let the walker fall (R1), never buzz a healthy walker (R2), never buzz the weak foot (R3), and bring the walk back near normal (R4), written in STL | `stl_monitor/docs/v1_single_threshold.md` |
| Policy A: load symmetry | design and results | `policies/symmetry.py` (description at the top), `results/carc_runs.md` |
| Policy B: STL monitor | formulas, learned thresholds, cue state machine, version 1 to version 2 | `stl_monitor/docs/v1_single_threshold.md`, `stl_monitor/docs/v2_hysteresis.md` |
| Verification and falsification | rtamt checks, falsification campaign, counterexamples found | `stl_monitor/docs/v2_hysteresis.md` sections 5-6 |
| Results and comparison | section 4 table | `stl_monitor/results/team_comparison/comparison.md` |
| Discussion and limits | section 8 below | - |
| Conclusion and future work | combine the strengths of both policies; fix false alarms; live tests with vibration motors | section 8 |

## 7. Figures and media

| file | shows | good for |
|---|---|---|
| `stl_monitor/results/team_comparison/fig_team_comparison.png` | all policies compared (falls, recovery, speed, false alarms) | headline results slide |
| `stl_monitor/results/v1_single_threshold/demo_s0.25_seed4.mp4` | the virtual walker with a very weak leg, without and with buzzing, side by side | demo |
| `stl_monitor/results/v2_hysteresis/figures/fig_v2_closed_loop.png` | leg strength and balance over time, version 1 vs version 2 | design iteration |
| `stl_monitor/results/v2_hysteresis/figures/fig_v2_bench.png` | where each walk ends up, all strength levels | results |
| `stl_monitor/results/v2_hysteresis/figures/fig_v2_falsification.png` | maps of where the requirements break | falsification |
| `stl_monitor/results/v1_single_threshold/figures/fig_hw_separation.png` | the timing signal on the real recordings, by walking style | data findings |
| `stl_monitor/results/v1_single_threshold/figures/fig_hw_traces.png` | every real recording, stride by stride | report appendix |
| `stl_monitor/data/gait_data_1/real_vs_generated.png` | real vs generated walks | data slide |

## 8. Careful wording: limits not to overclaim

- **One participant, 21 short walks.** Real-data results are a good sign, not proof.
- **The response to a buzz is assumed** in the simulator (a correct buzz restores 10 % of leg strength
  after 0.35 s). Real people may respond more slowly, less, or not at all.
- **Nothing has been tested live** on a person with vibration motors yet; everything was replayed or
  simulated.
- **The load-symmetry policy has not been run on the real insole.** It needs force in newtons; the
  real sensors give raw readings that max out and depend on how the insole sits.
- **The STL monitor reacts more slowly** (about 7 s) and very occasionally buzzes a healthy walker
  (2-3 times in 25 test walks).
- **Neither policy can detect carrying a weight on one side** with the current insole.
- **Simulator numbers depend on the computer.** The same run gives slightly different walks on
  different machines (for example the CARC cluster vs a laptop), so only compare numbers from the same
  table (section 4 is all from one computer).

**Next steps worth mentioning:** combine the two policies (the load-symmetry policy's fast, step-by-step
decisions with the STL monitor's timing signal, which works on the real insole, and its formal checks);
reduce false alarms; build the link from the real insole to the simulator; live tests with motors.

## 9. Words you might need

| word | meaning |
|---|---|
| policy | the decision-making logic: sensor readings in, "buzz or not, which foot" out |
| simulator / test bench | a virtual walking person used to test policies safely |
| calf strength | how strong the virtual person's weak calf is; 1.0 = healthy, 0.25 = very weak |
| threshold | how lopsided the walk must be before the insole reacts |
| hysteresis | separate on and off levels, like a thermostat |
| STL (Signal Temporal Logic) | a precise way to write rules over time, e.g. "for the last 3 steps, the left foot stayed down longer than normal" (a course topic) |
| LTL | a related logic used here for the buzzing rules, e.g. "never buzz twice within 4 steps" |
| robustness | how far a rule is from being broken; positive means it holds with room to spare |
| falsification | deliberately searching for the situations where the system fails |
| rtamt | the course's software tool that checks STL rules automatically |
| logistic regression | a simple machine-learning model, used here only as a comparison |

## 10. Where to find more

- Plain summary of the STL monitor work: [`stl_monitor/README.md`](stl_monitor/README.md)
- STL monitor technical details: [`stl_monitor/docs/`](stl_monitor/docs/)
- Load-symmetry policy and its cluster runs: [`policies/symmetry.py`](policies/symmetry.py), [`results/carc_runs.md`](results/carc_runs.md)
- The simulator test bench: [`README.md`](README.md)
- Full comparison numbers: [`stl_monitor/results/team_comparison/comparison.md`](stl_monitor/results/team_comparison/comparison.md)
