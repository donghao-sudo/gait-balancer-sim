"""Record noisy 100 Hz FSR frames for tuning. args: strength seed seconds"""
import sys, numpy as np
sys.path.insert(0, "/home/haodong/gait_sim")
from gaitsim.kinesis_walker import KinesisWalker
from gaitsim.patient import Impairment
from gaitsim.sim import FSRSensor, CHANNELS
c, seed, T = float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
w = KinesisWalker(); w.reset(seed); imp = Impairment(w, "left"); imp.set(c); fsr = FSRSensor(8.0, 1000 + seed); F = []
for k in range(int(T * 100)):
    f = fsr.read(w.step()); F.append([f["Time"], *[f[ch] for ch in CHANNELS]])
    if w.fallen: break
np.save(f"/home/haodong/gait_sim/scratch/ktune_c{c:.1f}_s{seed}.npy", np.array(F)); print("RES", c, seed, len(F), w.fallen, w.body_weight_n, flush=True)
