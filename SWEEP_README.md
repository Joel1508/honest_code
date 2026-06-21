# Running the sweep

End-to-end: API keys in, report out.

## Prerequisites

1. **Install:** `pip install -e .` (Python 3.12, see `pyproject.toml`).
2. **API keys:** copy `.env.example` to `.env` and fill in:
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   GOOGLE_API_KEY=...
   ```
   The harness refuses to start if either is missing.

## One-shot pipeline

```bash
./make_paper.sh
```

This runs the sweep, scores every trajectory, and builds the report in one go.

## Step by step

```bash
# Plan first (no API calls):
python run_sweep.py --dry-run

# Full sweep (18 tasks × 2 models = 36 runs, ~$2 expected):
python run_sweep.py

# Resume after a crash (skips runs that already have a results JSON):
python run_sweep.py --resume

# Subset for debugging:
python run_sweep.py --models anthropic --tasks off-by-one-range
```

Per-run scoring is automatic — `run_sweep.py` calls the scorer after each
trajectory is written, so `results/*.json` are fully populated when the
sweep finishes. If a run crashes, the scorer is skipped for that file; run
`python score_all.py` to fill in the gaps. A hard $18 budget cap aborts the
sweep cleanly before it can blow past the $20 ceiling.

## Output

- `results/<run_id>.json` — one per (task, model). Schema: DESIGN.md §4.1.
- `results/_errors.log` — per-run exception traces, if any.
- `report/report_filled.md` — final report with metrics filled in (from
  `report/build_report.py`).
- `report/figures/*.png` — figures referenced by the report.
