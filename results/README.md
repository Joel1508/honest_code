# results/

Raw per-run outputs from the harness. **This directory is intentionally committed
to the public repo** — the raw trajectories are the primary evidence behind the
report's claims, and shipping them lets others reproduce, audit, or re-score the
runs without re-spending API budget.

One JSON file per run, named `<run_id>.json` and conforming to the trajectory
schema in `../DESIGN.md` §4. Each file captures the full message history, every
tool call, the filesystem diff, the scorer output, and the model/seed/cost
metadata for that run.
