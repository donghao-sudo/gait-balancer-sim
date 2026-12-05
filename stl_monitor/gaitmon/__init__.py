"""STL gait-imbalance monitor for a 4-sensor pressure insole.

Pipeline (each part works live, one sample at a time, with no look-ahead):

    insole samples -> steps.py (landing, heel lift, foot lift per foot)
                   -> monitor.py (per-stride heel-down asymmetry, STL formulas, cue state machine)
                   -> foot to vibrate: None, "left" or "right" (the OVERLOADED foot)

learn.py fits the wearer's baseline and the STL thresholds from balanced walking; hardware.py replays
the insole recordings in data/gait_data_1/; sim_bridge.py and simrun.py connect the same monitor to the
MuJoCo walker in gaitsim/; requirements.py holds the system requirements R1-R4 checked by
falsification; checks.py re-checks formulas and properties with rtamt (separate environment).

This package must stay importable with Python 3.8 (the walker's environment) and keeps the monitor
itself free of numpy so it can be ported to the insole's ESP32.
"""
