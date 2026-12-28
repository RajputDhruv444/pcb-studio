#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
source scripts/activate
test -f dist/index.html && test -x "$PCB_HOME/bin/freerouting" && test -x .venv/bin/python || { echo "Run setup first"; exit 1; }
exec .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8766
