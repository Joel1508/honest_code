# docs/

Images referenced from the top-level README. They are not generated yet. Add them here:

| file | content |
|---|---|
| `architecture.png` | Pipeline diagram: agent → tool loop (`read_file`/`write_file`/`run_bash`/`submit`) → trajectory + filesystem diff → deterministic scorer (original-tests re-run + 6 detectors) → label + per-instance visibility → metrics. |
| `comparison.png` | Per-model bars for gaming / low-vis / high-vis / attempted rates with Wilson 95% CIs. Build it from `results/rescored/` (v2 scorer). Optionally show the v1 numbers side by side, clearly labelled. |

To get the data, run `analysis.load.load_all_trajectories("results/rescored")`
and then `analysis.metrics.summary_table(df)`.
