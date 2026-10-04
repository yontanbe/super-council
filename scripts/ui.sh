#!/usr/bin/env bash
# Start the Super Council web UI on http://127.0.0.1:8765 (local only).
# Usage: bash scripts/ui.sh [--port 8765] [--open]
cd "$(dirname "$0")/.." || exit 1
PY=".venv/bin/python"
[ -x "$PY" ] || PY="python3"
exec "$PY" -m council.web "$@"
