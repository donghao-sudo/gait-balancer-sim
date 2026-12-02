"""Test a feedback policy on the walking model at several levels of calf weakness.

    PY=third_party/Kinesis/.venv/bin/python
    $PY test_policy.py                                           # no policy: what happens without feedback
    $PY test_policy.py --policy policies/my_policy.py:MyPolicy   # your policy
    $PY test_policy.py --policy ... --strength 0.25 --seeds 0 --video

One calf (default: left) is weakened to `--strength` from the start. Every 10 ms the policy gets one
insole frame. A cue for the weak leg restores 0.10 of its strength 0.35 s later (the assumed
response of the wearer); a cue for the other leg is counted as wrong and changes nothing.
Strength 1.0 is the healthy walker: every cue there is a false alarm.

Results: <out>/<name>/summary.csv and, per run, fsr.csv, ground_truth.csv, ground_truth_steps.csv,
cues.csv, timeline.csv (and video.mp4 with --video).
"""

from __future__ import annotations

import argparse
import pathlib
import time

import numpy as np
import pandas as pd

from gaitsim.kinesis_walker import KinesisWalker
from gaitsim.patient import AdaptivePatient, Impairment
from gaitsim.policy import load_policy
from gaitsim.sim import CHANNELS, FSRSensor
from gaitsim.truth import ground_truth

ROOT = pathlib.Path(__file__).resolve().parent
NOISE_N = 8.0  # sensor noise, 1 sigma (about 1 % of body weight)
RESPONSE = dict(reaction_delay_s=0.35, gain=0.10, ceiling=1.0)  # assumed response of the wearer to a correct cue
EVAL_SEEDS = (0, 4, 5, 6, 7)


def load_symmetry(steps: pd.DataFrame, t0: float, t1: float) -> float:
    """100 (L - R) / mean of the mean load impulse per step, from ground truth, for steps starting in [t0, t1)."""
    s = steps[(steps.hs_time >= t0) & (steps.hs_time < t1)]
    left, right = s[s.side == "left"].impulse_ns, s[s.side == "right"].impulse_ns
    if len(left) < 2 or len(right) < 2:
        return float("nan")
    return float(100.0 * (left.mean() - right.mean()) / (0.5 * (left.mean() + right.mean())))


def write_video(path, images, captions, fps=25):
    import imageio.v2 as iio  # noqa: PLC0415
    from PIL import Image, ImageDraw  # noqa: PLC0415

    with iio.get_writer(path, fps=fps, macro_block_size=4, quality=7) as wr:
        for img, (text, cue) in zip(images, captions):
            im = Image.fromarray(img)
            d = ImageDraw.Draw(im)
            d.text((8, 6), text, fill=(255, 255, 255))
            if cue:
                d.rectangle((8, 22, 150, 40), fill=(200, 30, 30))
                d.text((12, 26), cue, fill=(255, 255, 255))
            wr.append_data(np.asarray(im))


def run(walker, policy, strength: float, side: str, seed: int, seconds: float, out: pathlib.Path, video: bool) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    walker.reset(seed)
    weak = Impairment(walker, side)
    weak.set(strength)
    sensor = FSRSensor(NOISE_N, 1000 + seed)
    wearer = AdaptivePatient(weak, **RESPONSE)
    policy.reset(dict(body_weight_n=walker.body_weight_n, dt=walker.dt, channels=list(CHANNELS)))
    start = walker.pelvis_xyz().copy()
    frames, timeline, cues, images, captions = [], [], [], [], []
    fall_time, last_cue = None, (-10.0, "")
    for k in range(int(round(seconds / walker.dt))):
        wearer.update(k * walker.dt)
        frame = sensor.read(walker.step())
        t = frame["Time"]
        t0 = time.perf_counter()
        cue = policy.step(dict(frame)) if fall_time is None else None
        compute_ms = (time.perf_counter() - t0) * 1e3
        if cue is not None:
            if cue not in ("left", "right"):
                raise SystemExit(f"policy.step returned {cue!r}; it must return None, 'left' or 'right'")
            correct = cue == side and strength < 1.0
            cues.append(dict(time=t, side=cue, correct=correct, strength_at_cue=weak.strength))
            last_cue = (t, f"CUE: load {cue} leg")
            if correct:
                wearer.receive(cue, t)
        frames.append(frame)
        timeline.append(dict(Time=t, calf_strength=weak.strength, cue=cue or "", compute_ms=compute_ms))
        if video and k % 4 == 0:
            images.append(walker.render(480, 300))
            captions.append((f"t = {t:5.1f} s   {side} calf strength {weak.strength:.2f}", last_cue[1] if t - last_cue[0] < 1.5 else ""))
        if walker.fallen:
            fall_time = t if fall_time is None else fall_time
            if not video or t >= fall_time + 2.0:  # keep filming the fall for a moment
                break
    t_end = frames[-1]["Time"] if fall_time is None else fall_time
    dist = float(np.linalg.norm(walker.pelvis_xyz()[:2] - start[:2]))
    events, steps = ground_truth(*walker.substep_log())
    pd.DataFrame(frames)[["Time", *CHANNELS]].round(2).to_csv(out / "fsr.csv", index=False)
    events.to_csv(out / "ground_truth.csv", index=False)
    steps.round(4).to_csv(out / "ground_truth_steps.csv", index=False)
    pd.DataFrame(cues, columns=["time", "side", "correct", "strength_at_cue"]).round(4).to_csv(out / "cues.csv", index=False)
    tl = pd.DataFrame(timeline)
    tl.round(5).to_csv(out / "timeline.csv", index=False)
    if video and images:
        write_video(out / "video.mp4", images, captions)
    return dict(
        strength=strength, side=side, seed=seed, fell=fall_time is not None, walked_s=round(t_end, 2), distance_m=round(dist, 1),
        cues=len(cues), wrong_cues=sum(not c["correct"] for c in cues), first_cue_s=cues[0]["time"] if cues else None,
        final_strength=round(float(tl.calf_strength.iloc[-1]), 2), load_symmetry_last_15s=round(load_symmetry(steps, t_end - 15.0, t_end), 1),
        compute_ms_mean=round(float(tl.compute_ms.mean()), 4), compute_ms_max=round(float(tl.compute_ms.max()), 3))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--policy", default="none", help="'none' or path/to/file.py:ClassName")
    ap.add_argument("--strength", nargs="*", type=float, default=[1.0, 0.5, 0.4, 0.3, 0.25], help="calf strength levels (1.0 = healthy)")
    ap.add_argument("--side", default="left", choices=["left", "right"], help="which calf is weak")
    ap.add_argument("--seeds", nargs="*", type=int, default=list(EVAL_SEEDS))
    ap.add_argument("--seconds", type=float, default=90.0)
    ap.add_argument("--video", action="store_true", help="save a 3D video of every run (slower)")
    ap.add_argument("--out", default="bench_out")
    ap.add_argument("--name", default=None, help="results folder name (default: policy class name)")
    a = ap.parse_args()
    cwd = pathlib.Path.cwd()
    policy_spec = a.policy if a.policy == "none" or not a.policy.split(":")[0].endswith(".py") else str((cwd / a.policy.split(":")[0]).resolve()) + ":" + a.policy.partition(":")[2]
    out_root = (cwd / a.out).resolve()
    walker = KinesisWalker()  # changes the working directory to third_party/Kinesis
    policy = load_policy(policy_spec)
    out = out_root / (a.name or type(policy).__name__)
    rows = []
    print(f"policy {type(policy).__name__} | weak side {a.side} | {a.seconds:.0f} s per run | results in {out}", flush=True)
    for strength in a.strength:
        for seed in a.seeds:
            r = run(walker, policy, strength, a.side, seed, a.seconds, out / f"strength{strength:.2f}" / f"seed{seed}", a.video)
            rows.append(r)
            print(f"strength {strength:.2f} seed {seed}: {'FELL at' if r['fell'] else 'walked '} {r['walked_s']:5.1f} s, {r['distance_m']:6.1f} m | "
                  f"cues {r['cues']} (wrong {r['wrong_cues']}) first {r['first_cue_s']} | final strength {r['final_strength']:.2f} | "
                  f"load symmetry {r['load_symmetry_last_15s']:+.1f}", flush=True)
    walker.close()
    df = pd.DataFrame(rows)
    df.to_csv(out / "summary.csv", index=False)
    print("\nPer strength level:")
    for strength, g in df.groupby("strength", sort=False):
        print(f"  {strength:.2f}: fell {int(g.fell.sum())}/{len(g)} | mean distance {g.distance_m.mean():6.1f} m | cues per run {g.cues.mean():.1f} "
              f"(wrong {g.wrong_cues.mean():.1f}) | final strength {g.final_strength.mean():.2f} | load symmetry {g.load_symmetry_last_15s.mean():+.1f}")


if __name__ == "__main__":
    main()
