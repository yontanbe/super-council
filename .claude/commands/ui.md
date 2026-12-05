---
description: Start the Super Council web UI (chat page and console)
argument-hint: optional port
---
Start the Super Council web UI.

1. Use the port in $ARGUMENTS if one was given, otherwise 8765. Run bash scripts/ui.sh --port <port> in the background (it keeps running). If the port is busy, try the next one.
2. Wait a moment, then check that http://127.0.0.1:<port>/api/status answers.
3. Tell me in Hebrew the address to open. The main page is a chat in the style of ChatGPT: pick one model at the top for a direct chat, or several for a council. The console is at /console, with live runs, history, the roster and keys editor, and the health check. Remind me it listens on 127.0.0.1 only.
