"""Side-by-side video: the same impaired walker without feedback (open loop) and with feedback (closed loop).

  .venv/bin/python make_comparison.py                       # left calf fixed at 0.5
  .venv/bin/python make_comparison.py --pair progressive    # left calf keeps weakening; without feedback it falls
"""

from __future__ import annotations

import argparse
import json
import pathlib

import imageio.v2 as iio
import matplotlib
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent
FONT = str(pathlib.Path(matplotlib.__file__).parent / "mpl-data/fonts/ttf/DejaVuSans-Bold.ttf")
BAR = 56  # height of the status bar above each panel


def status_bar(width, title, t, strides, ref, thr, cue_text, fall_time=None):
    """Title plus the controller's current reading: latest multi-stride symmetry index, in or out of band."""
    seen = strides[(strides.time <= t) & strides.si_mean.notna()]
    img = Image.new("RGB", (width, BAR), (25, 25, 25))
    d = ImageDraw.Draw(img)
    d.text((8, 4), title, fill=(255, 255, 255), font=ImageFont.truetype(FONT, 17))
    if fall_time is not None and t >= fall_time:
        d.rectangle((8, 30, 20, 48), fill=(210, 45, 45))
        txt = f"FELL at t = {fall_time:.1f} s"
    elif len(seen):
        si = float(seen.si_mean.iloc[-1])
        ok = abs(si - ref) <= thr
        d.rectangle((8, 30, 20, 48), fill=(40, 170, 70) if ok else (210, 45, 45))
        txt = f"load symmetry {si:+.0f}%  ({'within' if ok else 'OUTSIDE'} normal band)"
    else:
        txt = "measuring..."
    d.text((28, 31), txt, fill=(235, 235, 235), font=ImageFont.truetype(FONT, 13))
    f13 = ImageFont.truetype(FONT, 13)
    d.text((width - 8 - d.textlength(cue_text, font=f13), 7), cue_text, fill=(235, 235, 235), font=f13)
    return np.asarray(img)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="outputs_kinesis")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--pair", default="fixed", choices=["fixed", "progressive"])
    a = ap.parse_args()
    names = dict(fixed=("open_loop", "closed_loop"), progressive=("progressive_open", "progressive_closed"))[a.pair]
    out = ROOT / a.out
    cal = json.loads((out / "calibration.json").read_text())["ref_si"]
    thr = json.loads((out / "config.json").read_text())["balance"]["threshold"]
    sides = []
    for name, title, delivered in ((names[0], "WITHOUT feedback", False), (names[1], "WITH feedback", True)):
        d = out / name / f"seed{a.seed}"
        r = iio.get_reader(d / "video.mp4")
        sides.append(dict(title=title, reader=r, n=r.count_frames(), strides=pd.read_csv(d / "strides.csv"),
                          cues=pd.read_csv(d / "cues.csv"), delivered=delivered,
                          fall=json.loads((d / "summary.json").read_text()).get("fall_time")))
    fps = sides[0]["reader"].get_meta_data()["fps"]
    n = max(s["n"] for s in sides)
    dst = out / (f"comparison_seed{a.seed}.mp4" if a.pair == "fixed" else f"comparison_{a.pair}_seed{a.seed}.mp4")
    big = ImageFont.truetype(FONT, 30)
    with iio.get_writer(dst, fps=fps, macro_block_size=4, quality=7) as wr:
        for i in range(n):
            t = i / fps
            cols = []
            for s in sides:
                frame = s["reader"].get_data(min(i, s["n"] - 1))  # a walker that fell stays on its last frame
                if s["fall"] is not None and t >= s["fall"]:
                    im = Image.fromarray(frame)
                    dr = ImageDraw.Draw(im)
                    dr.rectangle((120, 120, 360, 170), fill=(200, 30, 30))
                    dr.text((240 - dr.textlength("FELL", font=big) / 2, 127), "FELL", fill=(255, 255, 255), font=big)
                    frame = np.asarray(im)
                n_cues = int((s["cues"].time <= min(t, s["n"] / fps)).sum())
                cue_text = f"cues delivered: {n_cues}" if s["delivered"] else f"cues withheld: {n_cues}"
                bar = status_bar(frame.shape[1], s["title"], t, s["strides"], cal, thr, cue_text, s["fall"])
                cols.append(np.concatenate([bar, frame], axis=0))
            sep = np.full((cols[0].shape[0], 4, 3), 255, np.uint8)
            wr.append_data(np.concatenate([cols[0], sep, cols[1]], axis=1))
    print("wrote", dst, f"({n} frames, {fps:.0f} fps)")


if __name__ == "__main__":
    main()
