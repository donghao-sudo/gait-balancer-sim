"""Run the four scenarios on the 3D musculoskeletal walker and export data, ground truth and videos.

Natural gait (pretrained KINESIS motion-imitation policy; needs Kinesis' own Python environment):
  cd third_party/Kinesis && MUJOCO_GL=egl .venv/bin/python ../../run_scenarios.py --walker kinesis
Original forefoot gait (DEP-RL baseline):
  MUJOCO_GL=egl .venv/bin/python run_scenarios.py --walker deprl

Outputs: outputs_kinesis/ or outputs/ <scenario>/seed<k>/{fsr.csv, ground_truth.csv, ...}; video.mp4 for --video-seeds.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import time

import numpy as np
import pandas as pd

from gaitsim.controller import BalanceConfig, BalanceController, DetectorConfig, StreamingGaitDetector, calibrate
from gaitsim.evaluate import score_events, summarize
from gaitsim.patient import AdaptivePatient, Impairment
from gaitsim.sim import CHANNELS, FSRSensor
from gaitsim.truth import ground_truth

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "outputs"  # set per walker in main()
CALIB_SEEDS = (1, 9, 10)  # used for calibration and for tuning window/threshold; never for evaluation
EVAL_SEEDS = (0, 4, 5, 6, 7)
NOISE_N = 8.0  # FSR noise, 1 sigma (about 1 % of body weight)
WEAK = 0.5  # left plantarflexor strength in the impaired scenarios
PATIENT = dict(reaction_delay_s=0.35, gain=0.10, ceiling=1.0)
# Per walker: output folder and the balance-controller settings tuned on CALIB_SEEDS for that gait.
WALKERS = {
    "deprl": dict(out="outputs", balance=dict(metric="impulse_bws", threshold=12.0, window=5)),
    "kinesis": dict(out="outputs_kinesis", balance=dict(metric="impulse_bws", threshold=10.0, window=3)),
}
BALANCE = WALKERS["deprl"]["balance"]


def make_walker(kind: str):
    if kind == "kinesis":
        from gaitsim.kinesis_walker import KinesisWalker  # noqa: PLC0415

        return KinesisWalker()
    from gaitsim.sim import MyoWalker  # noqa: PLC0415

    return MyoWalker()
# schedule: (time, left plantarflexor strength); feedback: does the patient receive the cues?
SCENARIOS = {
    "healthy": dict(T=60.0, schedule=[], feedback=True),
    "open_loop": dict(T=60.0, schedule=[(0.0, WEAK)], feedback=False),
    "closed_loop": dict(T=60.0, schedule=[(0.0, WEAK)], feedback=True),
    "sudden": dict(T=80.0, schedule=[(20.0, WEAK)], feedback=True),
    # Progressive weakening: from 5 s on the left calf loses 0.015 of its strength per second. Below about
    # 0.3 this walker falls. Not part of the pooled report; made for the with/without-feedback comparison.
    "progressive_open": dict(T=90.0, schedule=[], feedback=False, decay_per_s=0.015, decay_start=5.0, post_fall_s=2.0),
    "progressive_closed": dict(T=90.0, schedule=[], feedback=True, decay_per_s=0.015, decay_start=5.0, post_fall_s=2.0),
}


def get_calibration(w, force: bool = False) -> dict:
    path = OUT / "calibration.json"
    if path.exists() and not force:
        return json.loads(path.read_text())
    runs = []
    for seed in CALIB_SEEDS:
        w.reset(seed)
        fsr, frames = FSRSensor(NOISE_N, 1000 + seed), []
        for _ in range(6000):
            frames.append(fsr.read(w.step()))
            if w.fallen:
                break
        runs.append(dict(seed=seed, seconds=frames[-1]["Time"], **calibrate(frames, w.body_weight_n, BALANCE["metric"])))
    cal = dict(ref_si=float(np.mean([r["ref_si"] for r in runs])), stride_sd=float(np.mean([r["sd"] for r in runs])), runs=runs)
    OUT.mkdir(exist_ok=True)
    path.write_text(json.dumps(cal, indent=1))
    return cal


def run(w, name: str, seed: int, cal: dict, video: bool, style: str = "skeleton") -> dict:
    spec = SCENARIOS[name]
    out = OUT / name / f"seed{seed}"
    out.mkdir(parents=True, exist_ok=True)
    w.reset(seed)
    imp = Impairment(w, "left")
    imp.set(1.0)
    fsr = FSRSensor(NOISE_N, 1000 + seed)
    det = StreamingGaitDetector(w.body_weight_n, DetectorConfig())
    bal = BalanceController(BalanceConfig(ref_si=cal["ref_si"], **BALANCE))
    patient = AdaptivePatient(imp, **PATIENT)
    schedule = sorted(spec["schedule"])
    frames, timeline, images = [], [], []
    fall_time = None
    for k in range(int(round(spec["T"] / w.dt))):
        now = k * w.dt
        while schedule and now >= schedule[0][0] - 1e-9:
            imp.set(schedule.pop(0)[1])
        if spec.get("decay_per_s") and now >= spec.get("decay_start", 0.0):
            imp.set(max(0.0, imp.strength - spec["decay_per_s"] * w.dt))
        patient.update(now)
        frame = fsr.read(w.step())
        t0 = time.perf_counter()
        cue = None
        for step in det.process(frame):
            cue = bal.update(step, frame["Time"]) or cue
        compute_ms = (time.perf_counter() - t0) * 1e3
        if cue is not None and spec["feedback"]:
            patient.receive(cue, frame["Time"])
        frames.append(frame)
        timeline.append(dict(Time=frame["Time"], left_calf_strength=imp.strength, left_load_bw=det.load["left"],
                             right_load_bw=det.load["right"], compute_ms=compute_ms, cue=int(cue is not None)))
        if video and k % 4 == 0:
            images.append(w.render(480, 300, style=style))
        if w.fallen:
            fall_time = frame["Time"] if fall_time is None else fall_time
            if frame["Time"] >= fall_time + spec.get("post_fall_s", 0.0):  # keep filming the fall for a moment
                break
    t_end = frames[-1]["Time"]
    t_valid = t_end if fall_time is None else fall_time  # gait metrics only make sense while walking
    t_sub, f_sub = w.substep_log()
    truth_ev, truth_steps = ground_truth(t_sub, f_sub)
    imp.set(1.0)

    det_ev = pd.DataFrame(det.events, columns=["Time", "side", "event", "decided_at"]).sort_values("Time")
    tl = pd.DataFrame(timeline)
    pd.DataFrame(frames)[["Time", *CHANNELS]].round(2).to_csv(out / "fsr.csv", index=False)
    truth_ev.to_csv(out / "ground_truth.csv", index=False)
    truth_steps.round(4).to_csv(out / "ground_truth_steps.csv", index=False)
    det_ev.round(4).to_csv(out / "detected_events.csv", index=False)
    pd.DataFrame(det.steps).round(4).to_csv(out / "detected_steps.csv", index=False)
    strides = pd.DataFrame(bal.strides)
    strides.round(4).to_csv(out / "strides.csv", index=False)
    cues = pd.DataFrame(bal.cues, columns=["time", "stride", "si_mean", "deviation", "overloaded_side", "underloaded_side", "action", "last_to_time"])
    cues.round(4).to_csv(out / "cues.csv", index=False)
    pd.DataFrame(patient.responses, columns=["time", "strength_before", "strength_after"]).to_csv(out / "responses.csv", index=False)
    tl.round(5).to_csv(out / "timeline.csv", index=False)

    # --- scoring against the simulator's ground truth (first second excluded: detector is arming)
    sc = score_events(truth_ev, det_ev, t_min=1.0, t_max=t_valid - 0.2)
    truth_to = truth_ev[truth_ev.event == "TO"].Time.to_numpy()
    cue_lat = [c["time"] - truth_to[np.argmin(np.abs(truth_to - c["last_to_time"]))] for c in bal.cues] if len(truth_to) else []
    onset = spec["schedule"][0][0] if spec["schedule"] else None
    after = [c["time"] for c in bal.cues if onset is not None and c["time"] >= onset]
    si = lambda a, b: float(strides[(strides.time >= a) & (strides.time < b)].si.mean())  # noqa: E731
    summary = dict(
        scenario=name, seed=seed, seconds=t_end, fallen=bool(w.fallen), fall_time=fall_time, feedback=spec["feedback"],
        min_strength=float(tl.left_calf_strength.min()),
        speed_mps=float(np.linalg.norm(w.pelvis_xyz()[:2]) / t_end),
        n_truth_steps=int(len(truth_steps)), n_detected_steps=int(len(det.steps)), n_strides=int(len(bal.strides)),
        events={ev: {k: v for k, v in sc[ev].items() if k not in ("errors", "decision_latency")} for ev in sc},
        timing_error_ms={ev: summarize(sc[ev]["errors"]) for ev in sc},
        decision_latency_ms={ev: summarize(sc[ev]["decision_latency"]) for ev in sc},
        _errors={ev: sc[ev]["errors"] for ev in sc}, _latency={ev: sc[ev]["decision_latency"] for ev in sc},
        compute_ms=summarize(tl.compute_ms.to_numpy(), scale=1.0),
        n_cues=int(len(bal.cues)), cue_times=[round(c["time"], 2) for c in bal.cues],
        cue_actions=sorted({c["action"] for c in bal.cues}),
        cue_latency_after_toe_off_ms=summarize(cue_lat),
        onset_s=onset, first_cue_after_onset_s=(after[0] - onset) if after else None,
        final_strength=float(tl.left_calf_strength.iloc[-1]),
        si_first_10s_after_onset=si(onset, onset + 10) if onset is not None else si(0, 10),
        si_last_15s=si(t_end - 15, t_end + 1), ref_si=cal["ref_si"],
    )
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    if video and images:
        from gaitsim.video import write_video  # noqa: PLC0415

        write_video(out / "video.mp4", images, tl, strides, bal.cues, cal["ref_si"], BALANCE["threshold"], name, fps=25)
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", nargs="*", default=["healthy", "open_loop", "closed_loop", "sudden"])
    ap.add_argument("--seeds", nargs="*", type=int, default=list(EVAL_SEEDS))
    ap.add_argument("--video-seeds", nargs="*", type=int, default=[0])
    ap.add_argument("--recalibrate", action="store_true")
    ap.add_argument("--style", default="skeleton", choices=["skeleton", "mannequin"], help="3D look of the video")
    ap.add_argument("--walker", default="kinesis", choices=list(WALKERS))
    ap.add_argument("--calibrate-only", action="store_true")
    a = ap.parse_args()
    global OUT, BALANCE
    OUT, BALANCE = ROOT / WALKERS[a.walker]["out"], WALKERS[a.walker]["balance"]
    w = make_walker(a.walker)
    cal = get_calibration(w, a.recalibrate)
    (OUT / "config.json").write_text(json.dumps(dict(walker=a.walker, balance=BALANCE, patient=PATIENT, weak=WEAK, noise_n=NOISE_N,
                                                    calib_seeds=CALIB_SEEDS, sim_hz=round(1 / w.sub_dt)), indent=1))
    if a.calibrate_only:
        print(json.dumps(cal, indent=1))
        return
    print(f"body weight {w.body_weight_n:.0f} N | reference SI {cal['ref_si']:+.1f} % (stride sd {cal['stride_sd']:.1f})", flush=True)
    for name in a.scenarios:
        for seed in a.seeds:
            t0 = time.time()
            s = run(w, name, seed, cal, video=seed in a.video_seeds, style=a.style)
            print(f"{name:12s} seed {seed}: {s['seconds']:5.1f}s fallen={int(s['fallen'])} "
                  f"F1 HS {s['events']['HS']['f1']:.3f} TO {s['events']['TO']['f1']:.3f} | cues {s['n_cues']} {s['cue_times']} "
                  f"| strength {s['final_strength']:.2f} | SI last 15 s {s['si_last_15s']:+.1f} | wall {time.time() - t0:.0f}s", flush=True)
    w.close()


if __name__ == "__main__":
    main()
