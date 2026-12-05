"""Demo video: the same weak-calf walker without and with the STL monitor, side by side.

    third_party/Kinesis/.venv/bin/python stl_monitor/experiments/v1_single_threshold/make_video.py [--strength 0.25] [--seed 4]

Both runs go through the test bench's own loop (test_policy.run). Frames are captured every 40 ms by
the walker wrapper and captioned with what the insole device would do: "VIBRATE RIGHT FOOT" (the
overloaded foot), its strength level, and the calf strength. Writes results/v1_single_threshold/demo_s<strength>_seed<seed>.mp4.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from gaitmon import simrun  # noqa: E402


def run(walker, policy_kind, params, strength, seed):
    import test_policy as tp  # noqa: PLC0415
    tp.RESPONSE = dict(reaction_delay_s=0.35, gain=0.10, ceiling=1.0)
    out = ROOT / "results" / "v1_single_threshold" / "sim" / "runs" / "video" / f"{policy_kind}_s{strength:.2f}_seed{seed}"
    pol = simrun.make_policy(policy_kind, params)
    lw = simrun.LoggingWalker(walker, render_every=4)
    res = tp.run(lw, pol, strength, "left", seed, 90.0, out, False)
    import pandas as pd  # noqa: PLC0415
    tl = pd.read_csv(out / "timeline.csv")
    return dict(images=lw.images, timeline=tl, vibs=getattr(pol, "vibrations", []), res=res)


def caption(img, lines, banner=None):
    from PIL import Image, ImageDraw  # noqa: PLC0415
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    for i, (txt, col) in enumerate(lines):
        d.text((8, 6 + 14 * i), txt, fill=col)
    if banner:
        d.rectangle((8, 6 + 14 * len(lines) + 2, 236, 6 + 14 * len(lines) + 20), fill=(241, 114, 48))
        d.text((12, 6 + 14 * len(lines) + 6), banner, fill=(255, 255, 255))
    return np.asarray(im)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strength", type=float, default=0.25)
    ap.add_argument("--seed", type=int, default=4)
    a = ap.parse_args()
    import torch  # noqa: PLC0415
    torch.set_num_threads(4)
    from gaitsim.kinesis_walker import KinesisWalker  # noqa: PLC0415
    walker = KinesisWalker()
    cal = json.loads((ROOT / "results" / "v1_single_threshold" / "sim" / "calibration.json").read_text())
    runs = {"none": run(walker, "none", None, a.strength, a.seed), "stl": run(walker, "stl", cal["monitor"], a.strength, a.seed)}
    walker.close()
    n = max(len(r["images"]) for r in runs.values())
    import imageio.v2 as iio  # noqa: PLC0415
    path = ROOT / "results" / "v1_single_threshold" / f"demo_s{a.strength:.2f}_seed{a.seed}.mp4"
    with iio.get_writer(path, fps=25, macro_block_size=4, quality=6) as wr:
        for i in range(n):
            panels = []
            for kind, title in (("none", "no feedback"), ("stl", "STL monitor + vibration")):
                r = runs[kind]
                t_img, img = r["images"][min(i, len(r["images"]) - 1)]
                ended = i >= len(r["images"])
                tl = r["timeline"]
                s = float(tl.calf_strength[tl.Time <= t_img + 1e-9].iloc[-1])
                lines = [(f"{title}", (255, 255, 255)), (f"t = {t_img:5.1f} s   left calf strength {s:.2f}", (255, 255, 255))]
                if r["res"]["fell"] and (ended or t_img >= r["res"]["walked_s"] - 0.05):
                    lines.append((f"FELL at {r['res']['walked_s']:.1f} s", (236, 70, 71)))
                recent = [v for v in r["vibs"] if 0 <= t_img - v["t"] < 1.5]
                banner = f"VIBRATE {recent[-1]['foot'].upper()} FOOT  (level {recent[-1]['level']})" if recent else None
                panels.append(caption(img, lines, banner))
            wr.append_data(np.concatenate(panels, axis=1))
    print("wrote", path, "| no feedback:", "fell" if runs["none"]["res"]["fell"] else "walked",
          "| STL:", "fell" if runs["stl"]["res"]["fell"] else "walked", f"({len(runs['stl']['vibs'])} vibrations)")


if __name__ == "__main__":
    main()
