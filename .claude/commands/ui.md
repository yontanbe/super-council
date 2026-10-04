---
description: Start the Super Council web UI (live view of every mode)
argument-hint: optional port
---
Start the Super Council web UI.

1. Use the port in $ARGUMENTS if one was given, otherwise 8765. Run bash scripts/ui.sh --port <port> in the background (it keeps running). If the port is busy, try the next one.
2. Wait a moment, then check that http://127.0.0.1:<port>/api/status answers.
3. Tell me in Hebrew the address to open, and that the page shows debate, swarm, deep and research runs live, the run history, the roster and keys editor, and the health check. Remind me it listens on 127.0.0.1 only.
