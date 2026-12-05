"""Merge the per-task summaries of carc/bench.slurm into bench_out/all_summary.csv and print a table."""
import glob
import pathlib

import pandas as pd

rows = []
for f in sorted(glob.glob("bench_out/*_*_*/*/summary.csv")):
    tag = pathlib.Path(f).parts[1]
    d = pd.read_csv(f)
    d.insert(0, "run", tag.split("_")[0])
    rows.append(d)
df = pd.concat(rows, ignore_index=True)
df.to_csv("bench_out/all_summary.csv", index=False)
g = df.groupby(["run", "side", "strength"], sort=False).agg(
    runs=("seed", "size"), fell=("fell", "sum"), cues=("cues", "mean"), wrong=("wrong_cues", "sum"),
    first_cue=("first_cue_s", "mean"), final_strength=("final_strength", "mean"),
    symmetry=("load_symmetry_last_15s", "mean"), compute_ms_max=("compute_ms_max", "max"))
print(g.round(2).to_string())
