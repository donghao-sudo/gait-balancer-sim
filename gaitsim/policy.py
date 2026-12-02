"""Interface between a feedback policy and the walking model.

A policy sees one insole frame every 10 ms and may answer with a cue. It needs two methods:

    reset(info)   called once before each run; must clear all internal state.
                  info = {"body_weight_n": float, "dt": 0.01, "channels": [...]}
    step(frame)   called every 10 ms with
                  {"Time": s, "left_forefoot": N, "left_heel": N, "right_forefoot": N, "right_heel": N}
                  (with sensor noise). Return None for no cue, or "left" / "right": the leg that
                  should take more load.

Subclassing `Policy` is optional; any object with these two methods works.
"""

from __future__ import annotations

import importlib
import importlib.util
import pathlib


class Policy:
    def reset(self, info: dict) -> None:
        pass

    def step(self, frame: dict):
        return None


class NoPolicy(Policy):
    """Never cues: shows what the walker does without feedback."""


def load_policy(spec: str):
    """'none', 'path/to/file.py:ClassName' or 'package.module:ClassName'."""
    if spec in (None, "", "none"):
        return NoPolicy()
    target, _, cls = spec.partition(":")
    if target.endswith(".py"):
        path = pathlib.Path(target).resolve()
        s = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(s)
        s.loader.exec_module(mod)
    else:
        mod = importlib.import_module(target)
    if not cls:
        raise SystemExit(f"--policy {spec}: add the class name, e.g. {target}:MyPolicy")
    return getattr(mod, cls)()
