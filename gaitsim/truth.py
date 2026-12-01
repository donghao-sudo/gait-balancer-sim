"""Ground-truth gait events from the simulator's 1 kHz noise-free contact forces.

A foot is "in contact" while its total normal contact force exceeds `thresh_n` (20 N, the usual
force-plate convention). The baseline gait bounces after the impact peak, so contact losses
shorter than `bounce_s` inside a stance are merged; they are not swing phases.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .sim import CHANNELS, SIDES


def contact_episodes(t, load, thresh_n=20.0, bounce_s=0.10, min_stance_s=0.10):
    """Returns [t_on, t_off, open_start, open_end] per stance; open_* marks stances cut by the recording."""
    on = np.asarray(load) > thresh_n
    d = np.diff(on.astype(np.int8))
    starts, ends = list(np.flatnonzero(d == 1) + 1), list(np.flatnonzero(d == -1) + 1)
    if on[0]:
        starts.insert(0, 0)
    if on[-1]:
        ends.append(len(on))
    eps = []
    for s, e in zip(starts, ends):
        t_off = t[e] if e < len(t) else t[-1] + (t[1] - t[0])
        if eps and t[s] - eps[-1][1] < bounce_s:
            eps[-1][1], eps[-1][3] = t_off, e == len(on)
        else:
            eps.append([t[s], t_off, s == 0, e == len(on)])
    return [e for e in eps if e[1] - e[0] >= min_stance_s or e[2] or e[3]]


def ground_truth(t, f, **kw) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(events, steps). events: Time, side, event in {HS, TO}. steps: one row per complete stance."""
    ev, steps = [], []
    for side in SIDES:
        load = f[:, CHANNELS.index(f"{side}_forefoot")] + f[:, CHANNELS.index(f"{side}_heel")]
        for t_on, t_off, open_start, open_end in contact_episodes(t, load, **kw):
            if not open_start:
                ev.append((t_on, side, "HS"))
            if not open_end:
                ev.append((t_off, side, "TO"))
            if not open_start and not open_end:
                m = (t >= t_on) & (t < t_off)
                steps.append((side, t_on, t_off, t_off - t_on, float(load[m].sum() * (t[1] - t[0]))))
    events = pd.DataFrame(ev, columns=["Time", "side", "event"]).sort_values("Time").reset_index(drop=True)
    steps = pd.DataFrame(steps, columns=["side", "hs_time", "to_time", "stance_s", "impulse_ns"])
    return events.round({"Time": 4}), steps.sort_values("hs_time").reset_index(drop=True)
