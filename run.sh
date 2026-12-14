#!/usr/bin/env bash
# Linux / macOS / Codespaces:  ./run.sh   (add --quick or --day 3 if needed)
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then
  echo "[FAIL] Python 3 is not installed - this itself is a lab gap (needed on Day 3). Install Python 3.11+."
  exit 1
fi
"$PY" lab_check.py "$@"
