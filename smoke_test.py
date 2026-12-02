"""10-second check that the walking model, the force channels, the ground truth and rendering all work.

    third_party/Kinesis/.venv/bin/python smoke_test.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from gaitsim.kinesis_walker import KinesisWalker  # noqa: E402
from gaitsim.sim import FSRSensor  # noqa: E402
from gaitsim.truth import ground_truth  # noqa: E402

walker = KinesisWalker()
walker.reset(seed=0)
start = walker.pelvis_xyz()
sensor = FSRSensor(8.0, seed=0)
frames = []
for _ in range(1000):
    frames.append(sensor.read(walker.step()))
    if walker.fallen:
        break
image = walker.render(320, 240)
dist = float(np.linalg.norm(walker.pelvis_xyz()[:2] - start[:2]))
events, steps = ground_truth(*walker.substep_log())
peak = max(f["left_heel"] + f["left_forefoot"] for f in frames) / walker.body_weight_n
print(f"walked {walker.time:.1f} s, fallen={walker.fallen}, distance {dist:.1f} m, steps {len(steps)}, render {image.shape}")
assert not walker.fallen and dist > 8 and len(steps) >= 10 and peak > 0.8, "smoke test failed"
print("OK")
