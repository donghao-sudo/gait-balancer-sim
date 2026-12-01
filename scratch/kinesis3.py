"""KinesisWalker at different physics rates: stability and gait numbers (60 s, seeds 1 and 9)."""
import sys, time, numpy as np, mujoco
sys.path.insert(0, "/home/haodong/gait_sim")
from gaitsim.kinesis_walker import KinesisWalker
from gaitsim.truth import ground_truth
for hz in (int(x) for x in sys.argv[1:]):
    w = KinesisWalker(sim_hz=hz); BW = w.body_weight_n
    for seed in (1, 9):
        w.reset(seed); t0 = time.time()
        for k in range(6000):
            w.step()
            if w.fallen: break
        t, f = w.substep_log(); ev, st = ground_truth(t, f); st = st[st.hs_time > 5]
        L, R = st[st.side == "left"], st[st.side == "right"]
        si = 100 * (L.impulse_ns.mean() - R.impulse_ns.mean()) / (0.5 * (L.impulse_ns.mean() + R.impulse_ns.mean()))
        print(f"sim {hz:5d} Hz seed {seed}: T={w.time:5.1f}s fell={int(w.fallen)} wall={time.time()-t0:.0f}s v={np.linalg.norm(w.pelvis_xyz()[:2])/w.time:.2f} total load {f.sum(1).mean()/BW:.2f}BW heel share {f[:, [1, 3]].sum()/f.sum():.2f} | L: n={len(L)} stance {L.stance_s.mean():.3f}±{L.stance_s.std():.3f} imp {L.impulse_ns.mean()/BW:.3f}±{L.impulse_ns.std()/BW:.3f} | R: n={len(R)} stance {R.stance_s.mean():.3f}±{R.stance_s.std():.3f} imp {R.impulse_ns.mean()/BW:.3f}±{R.impulse_ns.std()/BW:.3f} | SI {si:+.1f}", flush=True)
