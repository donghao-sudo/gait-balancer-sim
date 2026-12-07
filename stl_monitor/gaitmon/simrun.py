"""Closed-loop simulator runs for calibration, the bench runs and falsification.

Every run goes through the test bench's own loop, `test_policy.run` (walker, insole noise, weakness,
wearer response, ground truth), unchanged. Two things are added around it without editing the bench:
  * the wearer's response gain and reaction delay can be set per run (falsification searches them);
  * pelvis height is logged every 10 ms (requirement R1), by a thin wrapper around the walker.
After the run the monitor's per-stride trace is saved and R1-R4 are evaluated.

Runs are spread over worker processes, each with its own walker (`run_many`). Must run in Kinesis'
Python environment; on macOS MuJoCo needs MUJOCO_GL=cgl (set here when not already set).
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Callable, Dict, List, Optional

os.environ.setdefault("MUJOCO_GL", "cgl" if sys.platform == "darwin" else "egl")
ROOT = pathlib.Path(__file__).resolve().parents[1]   # stl_monitor/: gaitmon, results
REPO = ROOT.parent                                    # repository root: gaitsim/, test_policy.py (the test bench)
for _p in (REPO, ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402

from gaitmon import requirements as R  # noqa: E402
from gaitmon.monitor import MonitorParams  # noqa: E402

OTHER = {"left": "right", "right": "left"}


class LoggingWalker:
    """Delegates everything to the walker and records pelvis height after every 10 ms step."""

    def __init__(self, walker, render_every: int = 0, size=(480, 300)):
        self._w = walker
        self.pelvis = []
        self.render_every, self.size, self.images = render_every, size, []

    def __getattr__(self, name):
        return getattr(self._w, name)

    def reset(self, seed: int = 0):
        self.pelvis, self.images = [], []
        return self._w.reset(seed)

    def step(self):
        frame = self._w.step()
        self.pelvis.append((frame["Time"], float(self._w.pelvis_xyz()[2])))
        if self.render_every and len(self.pelvis) % self.render_every == 0:
            self.images.append((frame["Time"], self._w.render(*self.size).copy()))
        return frame


def make_policy(kind: str, params: Optional[dict] = None):
    from gaitmon import sim_bridge  # noqa: PLC0415
    from gaitsim.policy import NoPolicy  # noqa: PLC0415
    if kind == "none":
        return NoPolicy()
    if kind == "listen":
        return sim_bridge.ListeningPolicy()
    if kind == "stl":     # version 1, single threshold
        return sim_bridge.STLPolicy(MonitorParams.from_dict(params) if params else None)
    if kind == "hyst":    # version 2, hysteresis
        from gaitmon.hysteresis import HysteresisParams  # noqa: PLC0415
        return sim_bridge.HysteresisPolicy(HysteresisParams.from_dict(params) if params else None)
    if kind == "symmetry":  # the teammate's load-symmetry policy, policies/symmetry.py (unchanged)
        from gaitsim.policy import load_policy  # noqa: PLC0415
        return load_policy(f"{REPO / 'policies' / 'symmetry.py'}:SymmetryPolicy")
    raise ValueError(kind)


def run_one(walker, spec: dict) -> dict:
    """spec: id, out, policy ("none" | "listen" | "stl"), params (monitor dict, optional), strength, seed,
    seconds, gain, delay, side, healthy (load asymmetry of the healthy walker, for R4), video."""
    import test_policy as tp  # noqa: PLC0415

    out = pathlib.Path(spec["out"])
    out.mkdir(parents=True, exist_ok=True)
    side = spec.get("side", "left")
    tp.RESPONSE = dict(reaction_delay_s=spec["delay"], gain=spec["gain"], ceiling=1.0)
    policy = make_policy(spec["policy"], spec.get("params"))
    lw = LoggingWalker(walker)
    t0 = time.time()
    bench = tp.run(lw, policy, spec["strength"], side, spec["seed"], spec["seconds"], out, spec.get("video", False))
    wall = time.time() - t0
    pd.DataFrame(lw.pelvis, columns=["Time", "pelvis_z"]).round(5).to_csv(out / "pelvis.csv", index=False)
    trace, vibs, steps = [], [], []
    if hasattr(policy, "monitor"):
        trace, vibs, steps = policy.monitor.trace, policy.vibrations, policy.steps
        pd.DataFrame(trace).round(5).to_csv(out / "monitor_trace.csv", index=False)
        pd.DataFrame(vibs, columns=["t", "foot", "level"]).to_csv(out / "vibrations.csv", index=False)
        pd.DataFrame([dict(side=s.side, t_land=s.t_land, t_heel_lift=s.t_heel_lift, t_foot_lift=s.t_foot_lift,
                           t_decided=s.t_decided) for s in steps]).round(5).to_csv(out / "detected_steps.csv", index=False)
    gt = pd.read_csv(out / "ground_truth_steps.csv").to_dict("records")
    r4 = R.r4(gt, spec.get("healthy", 0.0), bench["fell"])
    pd.DataFrame(r4.pop("signal"), columns=["t", "rolling_load_asymmetry"]).round(4).to_csv(out / "r4_signal.csv", index=False)
    res = dict(id=spec["id"], policy=spec["policy"], strength=spec["strength"], seed=spec["seed"], gain=spec["gain"],
               delay=spec["delay"], side=side, fell=bench["fell"], walked_s=bench["walked_s"], distance_m=bench["distance_m"],
               bench_cues=bench["cues"], bench_wrong_cues=bench["wrong_cues"], final_strength=bench["final_strength"],
               load_symmetry_last_15s=bench["load_symmetry_last_15s"],
               vib_total=len(vibs), vib_weak_foot=sum(v["foot"] == side for v in vibs),
               vib_strong_foot=sum(v["foot"] == OTHER[side] for v in vibs),
               first_vib_s=vibs[0]["t"] if vibs else None, strides=len([r for r in trace if not r["warmup"]]),
               rho1=R.r1([z for _, z in lw.pelvis]), rho2=R.r2(trace) if trace else None,
               rho3=R.r3(vibs, side), rho4=r4["rho"], final_rolling_load_asymmetry=r4["final_rolling_asymmetry"],
               compute_ms_max=bench["compute_ms_max"], wall_s=round(wall, 1),
               healthy=spec.get("healthy", 0.0), params=spec.get("params"), first_cue_s=bench["first_cue_s"])
    if spec["policy"] != "none" and not hasattr(policy, "monitor"):
        # A bench policy without an STL monitor (e.g. "symmetry"): it has no vibration log or per-stride trace,
        # so the fields above would read 0 cues and R2/R3 would pass by default. Score them from the bench's own
        # cue log instead. The bench marks a cue correct when it names the weak leg (strength < 1.0), so
        #   vib_strong_foot = correct cues, vib_weak_foot = wrong cues (on a healthy walker every cue is wrong);
        #   rho2 / rho3 are Boolean (+1 held, -1 violated): this policy has no robustness for its decision.
        res.update(vib_total=bench["cues"], vib_strong_foot=bench["cues"] - bench["wrong_cues"],
                   vib_weak_foot=bench["wrong_cues"], first_vib_s=bench["first_cue_s"],
                   rho2=-1.0 if bench["cues"] else 1.0, rho3=-1.0 if bench["wrong_cues"] else 1.0)
    (out / "run.json").write_text(json.dumps(res, indent=1, default=float))
    return res


_WALKER = None


def _init_worker():
    global _WALKER
    os.environ.setdefault("MUJOCO_GL", "cgl" if sys.platform == "darwin" else "egl")
    import torch  # noqa: PLC0415
    torch.set_num_threads(1)
    from gaitsim.kinesis_walker import KinesisWalker  # noqa: PLC0415
    _WALKER = KinesisWalker()  # changes this process' working directory to third_party/Kinesis


def _job(spec: dict) -> dict:
    done = pathlib.Path(spec["out"]) / "run.json"
    if done.exists() and not spec.get("force"):
        return json.loads(done.read_text())
    return run_one(_WALKER, spec)


def _chain(cfg: dict) -> dict:
    """One Nelder-Mead falsification chain, run inside a worker. Minimises the robustness `cfg["rho"]`
    ("rho1" or "rho4") over x = (calf strength, response gain, reaction delay) within `cfg["bounds"]`,
    starting from `cfg["x0"]`, with `cfg["maxfev"]` simulator runs. Each run is a full 90 s closed loop."""
    import numpy as np  # noqa: PLC0415
    from scipy.optimize import minimize  # noqa: PLC0415

    lo, hi = np.array([b[0] for b in cfg["bounds"]]), np.array([b[1] for b in cfg["bounds"]])
    hist, cache = [], {}

    def f(u):
        x = lo + np.clip(u, 0.0, 1.0) * (hi - lo)
        key = tuple(np.round(x, 4))
        if key in cache:
            return cache[key]
        n = len(hist)
        spec = dict(cfg["base"], id=f"{cfg['name']}_e{n:02d}", out=str(pathlib.Path(cfg["out"]) / f"e{n:02d}"),
                    strength=float(key[0]), gain=float(key[1]), delay=float(key[2]))
        r = _job(spec)
        hist.append(dict(r, chain=cfg["name"], eval=n))
        cache[key] = float(r[cfg["rho"]])
        return cache[key]

    u0 = (np.array(cfg["x0"]) - lo) / (hi - lo)
    simplex = [u0] + [np.clip(u0 + cfg.get("step", 0.15) * np.eye(3)[i] * (1 if u0[i] < 0.5 else -1), 0, 1) for i in range(3)]
    minimize(f, u0, method="Nelder-Mead",
             options=dict(maxfev=cfg["maxfev"], initial_simplex=np.array(simplex), xatol=0.01, fatol=0.002))
    return dict(name=cfg["name"], rho=cfg["rho"], history=hist)


def run_chains(cfgs: List[dict], workers: int = 4) -> List[dict]:
    import multiprocessing as mp  # noqa: PLC0415
    with ProcessPoolExecutor(max_workers=min(workers, len(cfgs)), mp_context=mp.get_context("spawn"),
                             initializer=_init_worker) as ex:
        return list(ex.map(_chain, cfgs))


def run_many(specs: List[dict], workers: int = 10, on_result: Optional[Callable[[dict], None]] = None) -> List[dict]:
    """Run specs in parallel worker processes (each keeps one walker). Finished runs (run.json present)
    are not repeated, so an interrupted batch can be restarted."""
    import multiprocessing as mp  # noqa: PLC0415
    results: Dict[str, dict] = {}
    todo = []
    for s in specs:
        done = pathlib.Path(s["out"]) / "run.json"
        if done.exists() and not s.get("force"):
            results[s["id"]] = json.loads(done.read_text())
        else:
            todo.append(s)
    if todo:
        with ProcessPoolExecutor(max_workers=min(workers, len(todo)), mp_context=mp.get_context("spawn"),
                                 initializer=_init_worker) as ex:
            futs = {ex.submit(_job, s): s for s in todo}
            for f in as_completed(futs):
                r = f.result()
                results[r["id"]] = r
                if on_result:
                    on_result(r)
    return [results[s["id"]] for s in specs]
