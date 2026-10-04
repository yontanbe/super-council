---
description: Run one of the five council templates (idea, position, personal, viral, aijob)
argument-hint: template name and the details
---
Run a council template: $ARGUMENTS

1. Call list_templates and pick the template that matches: idea (evaluate a new mobile, web, Web3 or AI idea), position (review a stock position I hold), personal (my own financial situation), viral (fact check a viral claim), aijob (will AI replace my job).
2. Fill the fields from what I wrote. If a required field is missing, ask me for it before running. For personal, never invent numbers.
3. Call council_template with the template name and inputs_json. Use the template's default mode unless I asked for swarm or deep.
4. If the output is the short view, read the full run with council_runs.
5. Answer me in Hebrew, following the template's verdict sections. Treat every number under Numbers not found in the evidence pack as unverified. Money templates are research and education, not advice. Follow the style rules in CLAUDE.md.
