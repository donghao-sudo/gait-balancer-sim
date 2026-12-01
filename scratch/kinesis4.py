"""Dose-response of unilateral weakness with the Kinesis walker. args: group(calf|leg) strength seed"""
import sys, numpy as np
sys.path.insert(0, "/home/haodong/gait_sim")
from gaitsim.kinesis_walker import KinesisWalker
from gaitsim.patient import Impairment
from gaitsim.sim import FSRSensor
from gaitsim.controller import StreamingGaitDetector, BalanceController, BalanceConfig
from gaitsim.truth import ground_truth
group, c, seed = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
w = KinesisWalker(); BW = w.body_weight_n
w.reset(seed); imp = Impairment(w, "left"); fsr = FSRSensor(8.0, 1000 + seed)
det = StreamingGaitDetector(BW); bals = {k: BalanceController(BalanceConfig(metric=k, threshold=1e9, window=1)) for k in ("impulse_bws", "stance_s", "peak_bw")}
for k in range(4000):
    if k == 0:
        imp.set(c) if group == "calf" else w.set_capacity("left", c)
    f = fsr.read(w.step())
    for st in det.process(f):
        for b in bals.values(): b.update(dict(st), f["Time"])
    if w.fallen: break
t, f = w.substep_log()
out = f"{group} x{c:.2f} seed {seed}: T={w.time:4.1f} fell={int(w.fallen)} v={np.linalg.norm(w.pelvis_xyz()[:2])/w.time:.2f} heel {f[:, [1, 3]].sum()/f.sum():.2f} |"
for k, b in bals.items():
    si = np.array([x["si"] for x in b.strides if x["time"] > 8.0])
    out += f" {k[:7]} SI {si.mean():+6.1f}±{si.std():4.1f} (n={len(si)})" if len(si) > 3 else f" {k[:7]} n/a"
print("RES", out, flush=True)
