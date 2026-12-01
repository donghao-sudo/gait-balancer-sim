import sys, itertools, numpy as np
sys.path.insert(0, "/home/haodong/gait_sim")
from gaitsim.sim import CHANNELS
from gaitsim.controller import StreamingGaitDetector, BalanceController, BalanceConfig, calibrate
BW = 791.9; TUNE = (1, 9, 10)
load = lambda c, s: [dict(zip(["Time", *CHANNELS], r)) for r in np.load(f"/home/haodong/gait_sim/scratch/ktune_c{c:.1f}_s{s}.npy")]
D = {(c, s): load(c, s) for c in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5) for s in TUNE}
def replay(F, **cfg):
    det = StreamingGaitDetector(BW); bal = BalanceController(BalanceConfig(**cfg))
    for f in F:
        for st in det.process(f): bal.update(st, f["Time"])
    return bal
cal = [calibrate(D[(1.0, s)], BW, "impulse_bws") for s in TUNE]
ref = float(np.mean([c["ref_si"] for c in cal])); print("ref_si %.1f, stride sd %s" % (ref, [round(c["sd"], 1) for c in cal]))
for c in (0.9, 0.8, 0.7, 0.6, 0.5):
    print(f"c={c}: mean SI", [round(float(np.mean([x['si'] for x in replay(D[(c, s)], threshold=1e9, window=1).strides if x['time'] > 8])), 1) for s in TUNE])
for win, thr in itertools.product((2, 3, 4, 5), (6, 8, 10, 12)):
    fa = [len(replay(D[(1.0, s)], ref_si=ref, threshold=thr, window=win).cues) for s in TUNE]
    row = {c: [(replay(D[(c, s)], ref_si=ref, threshold=thr, window=win).cues or [dict(time=float("nan"))])[0]["time"] for s in TUNE] for c in (0.9, 0.8, 0.7, 0.5)}
    print(f"window={win} thr={thr:2d}: false alarms {fa} | first cue c=0.9 {np.round(row[0.9],1)} c=0.8 {np.round(row[0.8],1)} c=0.7 {np.round(row[0.7],1)} c=0.5 {np.round(row[0.5],1)}")
