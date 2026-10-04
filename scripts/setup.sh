#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
chmod +x run_server.sh
echo "Done. Edit .env, then open Claude Code in this folder and run /mcp to confirm super-council is connected."
