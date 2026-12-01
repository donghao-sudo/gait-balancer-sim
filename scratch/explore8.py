"""Tune: how do stride SIs (3 metrics) behave in healthy walking and under left/right weakness?"""
import sys, numpy as np
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker, FSRSensor
from gaitsim.controller import StreamingGaitDetector, BalanceController, BalanceConfig
from gaitsim.truth import ground_truth
w = MyoWalker(); BW = w.body_weight_n
METRICS = ("impulse_bws", "stance_s", "peak_bw")
def run(seed, side=None, c=1.0, t_on=0.0, T=30.0):
    w.reset(seed); fsr = FSRSensor(8.0, seed)
    det = StreamingGaitDetector(BW); bals = {m: BalanceController(BalanceConfig(metric=m, threshold=1e9)) for m in METRICS}
    for k in range(int(T * 100)):
        if side and k == int(t_on * 100): w.set_capacity(side, c)
        f = fsr.read(w.step())
        for st in det.process(f):
            for m in METRICS: bals[m].update(dict(st), f["Time"])
        if w.fallen: break
    t, f = w.substep_log(); ev, steps = ground_truth(t, f)
    return det, bals, ev, steps, w.time, w.fallen
def desc(tag, seed, **kw):
    det, bals, ev, steps, T, fell = run(seed, **kw)
    s = f"{tag:14s} seed {seed} T={T:4.1f} fell={int(fell)} truth steps L/R {sum(steps.side=='left')}/{sum(steps.side=='right')} det {sum(s['side']=='left' for s in det.steps)}/{sum(s['side']=='right' for s in det.steps)} |"
    for m in METRICS:
        si = np.array([x["si"] for x in bals[m].strides[2:]])
        late = np.array([x["si"] for x in bals[m].strides if x["time"] > 5.0]) if kw else si
        s += f" {m[:7]}: {late.mean():+6.1f}±{late.std():4.1f} [{late.min():+.0f},{late.max():+.0f}]"
    print(s)
for seed in (0, 1, 4, 5, 6, 7, 9, 10): desc("healthy", seed)
for side in ("left", "right"):
    for c in (0.9, 0.8, 0.7, 0.6, 0.5):
        for seed in (0, 4): desc(f"{side} {c}", seed, side=side, c=c)
