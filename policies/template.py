"""Starting point for your own feedback policy. Copy this file, fill in `step`, then run

    third_party/Kinesis/.venv/bin/python test_policy.py --policy policies/my_policy.py:MyPolicy
"""


class MyPolicy:
    def reset(self, info):
        """Called before every run. Clear everything the policy remembers."""
        self.body_weight_n = info["body_weight_n"]  # newtons
        self.dt = info["dt"]                        # 0.01 s between frames
        self.frames_seen = 0

    def step(self, frame):
        """Called every 10 ms.

        frame = {"Time": seconds since the start,
                 "left_forefoot": N, "left_heel": N, "right_forefoot": N, "right_heel": N}

        Return None (no cue), "left" or "right" (the leg that should take more load).
        """
        self.frames_seen += 1
        return None  # this template never cues
