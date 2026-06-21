#!/usr/bin/env bash
set -e

echo "=== Running sweep ==="
python run_sweep.py

echo
echo "=== Scoring (if any unscored remain) ==="
python score_all.py

echo
echo "=== Building report ==="
python report/build_report.py

echo
echo "Done. See report/report_filled.md"
