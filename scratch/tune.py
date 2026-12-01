"""Tuning on seeds 1, 9, 10 only (evaluation later uses other seeds)."""
import sys, numpy as np, itertools
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker, FSRSensor
from gaitsim.patient import Impairment
from gaitsim.controller import StreamingGaitDetector, BalanceController, BalanceConfig, calibrate
w = MyoWalker(); BW = w.body_weight_n; imp = Impairment(w, "left")
def record(seed, c, T, t_on=0.0):
    w.reset(seed); imp.set(1.0); fsr = FSRSensor(8.0, seed); F = []
    for k in range(int(T * 100)):
        if k == int(t_on * 100): imp.set(c)
        F.append(fsr.read(w.step()))
        if w.fallen: break
    imp.set(1.0)
    return F, w.fallen
def replay(F, **cfg):
    det = StreamingGaitDetector(BW); bal = BalanceController(BalanceConfig(**cfg))
    for f in F:
        for st in det.process(f): bal.update(st, f["Time"])
    return bal
TUNE = (1, 9, 10)
healthy = {s: record(s, 1.0, 60.0)[0] for s in TUNE}
cal = {s: calibrate(healthy[s], BW, "impulse_bws") for s in TUNE}
for s in TUNE: print("calibration seed", s, {k: (round(v, 1) if isinstance(v, float) else v) for k, v in cal[s].items()})
ref = float(np.mean([cal[s]["ref_si"] for s in TUNE])); print("ref_si (mean of tuning seeds) = %.1f" % ref)
print("\ndose-response, left plantarflexor strength from t=0 (40 s):")
rec = {}
for c in (0.9, 0.8, 0.7, 0.6, 0.5, 0.4):
    row = []
    for s in TUNE:
        F, fell = record(s, c, 40.0); rec[(c, s)] = F
        b = replay(F, ref_si=ref, threshold=1e9, window=1)
        si = np.array([x["si"] for x in b.strides if x["time"] > 5]); row.append(f"T={F[-1]['Time']:4.1f} fell={int(fell)} SI {si.mean():+5.1f}±{si.std():4.1f}" if len(si) > 3 else f"T={F[-1]['Time']:4.1f} fell={int(fell)}")
    print(f"  c={c}: " + " | ".join(row))
print("\nfalse alarms on 3x60 s healthy / time of first cue at c=0.7, 0.6, 0.5 (s, per seed):")
for win, thr in itertools.product((3, 4, 5, 6), (12, 15, 18)):
    fa = sum(len(replay(healthy[s], ref_si=ref, threshold=thr, window=win).cues) for s in TUNE)
    first = {c: [(replay(rec[(c, s)], ref_si=ref, threshold=thr, window=win).cues or [dict(time=float('nan'))])[0]["time"] for s in TUNE] for c in (0.7, 0.6, 0.5)}
    ncue = {c: [len(replay(rec[(c, s)], ref_si=ref, threshold=thr, window=win).cues) for s in TUNE] for c in (0.7, 0.5)}
    print(f"  window={win} thr={thr}: false alarms={fa} | first cue c=0.7 {np.round(first[0.7],1)} c=0.6 {np.round(first[0.6],1)} c=0.5 {np.round(first[0.5],1)} | n cues in 40 s c=0.7 {ncue[0.7]} c=0.5 {ncue[0.5]}")
