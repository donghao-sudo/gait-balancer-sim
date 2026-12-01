import sys, numpy as np
sys.path.insert(0, ".")
from gaitsim.sim import MyoWalker
w = MyoWalker()
def run(seed, n=3000):
    w.reset(seed)
    for k in range(n):
        w.step()
        if w.fallen: break
    t, f = w.substep_log()
    return w.time, w.fallen, f / w.body_weight_n, w.pelvis_xyz()
ok = []
for seed in range(20):
    T, fell, f, p = run(seed)
    if not fell: ok.append(seed)
    print(f"seed {seed:2d}: {T:5.1f}s fallen={fell} | mean load L={f[:, :2].sum(1).mean():.2f} R={f[:, 2:].sum(1).mean():.2f} | heel share L={f[:,1].sum()/max(f[:,:2].sum(),1e-9):.2f} R={f[:,3].sum()/max(f[:,2:].sum(),1e-9):.2f} | pelvis {p.round(1)}")
print("walking seeds:", ok)
a = run(ok[0], 500)[2]; b = run(ok[1], 500)[2]; c = run(ok[0], 500)[2]
print("deterministic for same seed:", np.array_equal(a, c), "| different seeds differ:", not np.array_equal(a[:len(b)], b[:len(a)]))
