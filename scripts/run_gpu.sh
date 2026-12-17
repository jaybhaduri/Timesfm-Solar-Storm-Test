#!/usr/bin/env bash
# Run on the GPU box (server env in /workspace/env.sh; models cached under /workspace/hf).
#   bash scripts/run_gpu.sh all
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
PY="${STORM_PYTHON:-python3}"

case "${1:-}" in
  all)
    "$PY" -m pytest -q tests
    [ -f data/snapshot/omni2_hourly_dst_kp_1963-2026.csv ] || "$PY" -m storm snapshot
    "$PY" -m storm freeze
    "$PY" -m storm generate
    "$PY" -m storm score
    echo
    echo "Done. Report: outputs/REPORT.md  Scores: outputs/scores.json  Figures: outputs/figures/"
    ;;
  *)
    echo "usage: bash scripts/run_gpu.sh all"; exit 2 ;;
esac
