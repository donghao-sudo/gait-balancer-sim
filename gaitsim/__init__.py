"""Gait simulation package."""
import os

# MuJoCo picks its OpenGL backend when it is first imported. Default to EGL (headless rendering)
# unless the caller has already chosen one, so rendering works without setting MUJOCO_GL by hand.
os.environ.setdefault("MUJOCO_GL", "egl")
