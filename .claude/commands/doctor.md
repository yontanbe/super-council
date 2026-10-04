---
description: Check which council seats and scrapers actually work
argument-hint: optional domain
---
Check the council health: $ARGUMENTS

1. Call council_status to see the roster per domain and which keys are missing.
2. Call council_doctor (with scrapers_check true) to ping every seat with a tiny prompt. Mention that each ping is a real call.
3. Answer me in Hebrew: which seats work and how fast, which failed and the exact fix (missing key, wrong model id, no credit), and which scrapers are on. For a wrong model id, call list_provider_models for that provider and suggest the closest current id for .env.
