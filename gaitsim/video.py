"""Demo video: 3D render on top, symmetry index / strength timeline with a moving cursor below."""

from __future__ import annotations

import imageio.v2 as iio
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def _panel(tl, strides, cues, ref_si, thr, width, height):
    fig, ax = plt.subplots(figsize=(width / 100, height / 100), dpi=100)
    t_end = float(tl.Time.iloc[-1])
    ax.axhspan(ref_si - thr, ref_si + thr, color="tab:green", alpha=0.15, lw=0)
    ax.plot(strides.time, strides.si, ".", color="0.6", ms=3)
    m = strides.si_mean.notna()
    ax.plot(strides.time[m], strides.si_mean[m], "-o", color="tab:blue", ms=2.5, lw=1)
    for c in cues:
        ax.axvline(c["time"], color="tab:red", lw=1)
    ax.set_xlim(0, t_end)
    ax.set_ylim(ref_si - 60, ref_si + 60)
    ax.set_ylabel("load SI (%)", fontsize=7)
    ax.tick_params(labelsize=6)
    ax2 = ax.twinx()
    ax2.plot(tl.Time, tl.left_calf_strength, color="tab:orange", lw=1.2)
    ax2.set_ylim(0.3, 1.1)
    ax2.set_ylabel("left calf strength", fontsize=7, color="tab:orange")
    ax2.tick_params(labelsize=6)
    fig.subplots_adjust(left=0.09, right=0.91, top=0.97, bottom=0.14)
    fig.canvas.draw()
    img = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    x0 = ax.transData.transform((0, 0))[0]
    x1 = ax.transData.transform((t_end, 0))[0]
    plt.close(fig)
    return img, x0, x1, t_end


def write_video(path, images, tl, strides, cues, ref_si, thr, title, fps=25):
    h, w = images[0].shape[:2]
    panel, x0, x1, t_end = _panel(tl, strides, cues, ref_si, thr, w, 180)
    step = round((1.0 / fps) / float(tl.Time.iloc[1] - tl.Time.iloc[0]))
    cue_times = np.array([c["time"] for c in cues])
    with iio.get_writer(path, fps=fps, macro_block_size=4, quality=7) as wr:
        for i, img in enumerate(images):
            row = tl.iloc[min(i * step, len(tl) - 1)]
            t = float(row.Time)
            p = panel.copy()
            x = int(round(x0 + (x1 - x0) * t / t_end))
            p[:, max(x - 1, 0):x + 1] = (0, 0, 0)
            top = Image.fromarray(img)
            d = ImageDraw.Draw(top)
            d.text((8, 6), f"{title}   t = {t:5.1f} s   left calf strength {row.left_calf_strength:.2f}", fill=(255, 255, 255))
            recent = cue_times[(cue_times <= t) & (cue_times > t - 1.5)]
            if len(recent):
                c = cues[int(np.flatnonzero(cue_times == recent[-1])[0])]
                d.rectangle((8, 22, 250, 40), fill=(200, 30, 30))
                d.text((12, 26), f"CUE: {c['action']}  (dev {c['deviation']:+.0f})", fill=(255, 255, 255))
            wr.append_data(np.concatenate([np.asarray(top), p], axis=0))
