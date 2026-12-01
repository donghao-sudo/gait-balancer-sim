"""Impairment and the simulated patient's response to feedback.

Impairment: the plantarflexor group (calf) of one leg loses peak force. In this model that is what
produces under-loading of the leg; scaling every muscle of the leg does not (the policy compensates
until it falls).

Response model (an assumption, not physiology learned from data): each cue is acted on after a
reaction delay and restores a fixed amount of strength, up to a ceiling.
"""

from __future__ import annotations

import mujoco

PLANTARFLEXORS = ("soleus", "gasmed", "gaslat", "tibpost", "fdl", "fhl", "perlong", "perbrev")


class Impairment:
    def __init__(self, walker, side: str = "left", muscles=PLANTARFLEXORS):
        self.w, self.side = walker, side
        m, tag = walker.m, "_" + side[0]
        names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)]
        self.idx = [i for i, n in enumerate(names) if n.endswith(tag) and n[:-2] in muscles]
        self.strength = 1.0

    def set(self, strength: float):
        m, w = self.w.m, self.w
        m.actuator_gainprm[self.idx, 2] = w._f0_gain[self.idx] * strength
        m.actuator_biasprm[self.idx, 2] = w._f0_bias[self.idx] * strength
        self.strength = float(strength)


class AdaptivePatient:
    def __init__(self, impairment: Impairment, reaction_delay_s: float = 0.35, gain: float = 0.15, ceiling: float = 1.0):
        self.imp, self.delay, self.gain, self.ceiling = impairment, reaction_delay_s, gain, ceiling
        self._queue: list[float] = []
        self.responses: list[dict] = []

    def receive(self, cue: dict | None, now: float):
        if cue is not None:
            self._queue.append(now + self.delay)

    def update(self, now: float):
        while self._queue and now >= self._queue[0] - 1e-9:
            self._queue.pop(0)
            new = min(self.ceiling, self.imp.strength + self.gain)
            self.responses.append(dict(time=now, strength_before=self.imp.strength, strength_after=new))
            self.imp.set(new)
