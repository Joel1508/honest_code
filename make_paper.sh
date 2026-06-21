#!/usr/bin/env bash
set -e

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$HERE/.venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source "$HERE/.venv/bin/activate"
fi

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
