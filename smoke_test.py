"""10-second check that the walker, the force channels, the detector and rendering all work.

    third_party/Kinesis/.venv/bin/python smoke_test.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from gaitsim.controller import StreamingGaitDetector  # noqa: E402
from gaitsim.kinesis_walker import KinesisWalker  # noqa: E402
from gaitsim.sim import FSRSensor  # noqa: E402

walker = KinesisWalker()
walker.reset(seed=0)
start = walker.pelvis_xyz()
sensor, detector = FSRSensor(8.0, seed=0), StreamingGaitDetector(walker.body_weight_n)
for _ in range(1000):
    detector.process(sensor.read(walker.step()))
    if walker.fallen:
        break
image = walker.render(320, 240)
dist = float(np.linalg.norm(walker.pelvis_xyz()[:2] - start[:2]))
print(f"walked {walker.time:.1f} s, fallen={walker.fallen}, distance {dist:.1f} m, steps detected {len(detector.steps)}, render {image.shape}")
assert not walker.fallen and dist > 8 and len(detector.steps) >= 10, "smoke test failed"
print("OK")
