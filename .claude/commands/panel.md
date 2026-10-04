---
description: Several council agents in parallel on one question, then fact check and red team, then one verdict
argument-hint: question (tickers for stocks)
---
Run a full agent panel on: $ARGUMENTS

This uses several Claude Code subagents. Each one drives the Super Council with a different method, and two independent agents check the result. It costs about a debate, a swarm and two verification passes.

1. Pick the domain (general, stock, longterm or product) and the tickers, if any.
2. In ONE message, launch these two agents in parallel:
   - the debate agent for the domain: council-stock-analyst, council-longterm-analyst, council-idea-analyst, or council-researcher for general questions.
   - council-swarm-researcher with the same question and domain.
   Give each one the full question, the domain and the tickers.
3. When both are back, take the two run file names from their reports. In ONE message, launch in parallel:
   - council-fact-checker on the debate run and on the swarm run (one agent, both names).
   - council-red-team on the debate run.
4. You are the final chair. Answer me in Hebrew with: the verdict, where the debate and the swarm agree and where they differ, which claims the fact checker verified, contradicted or could not verify, the red team's strongest objection and whether the verdict survives it, what to verify next, and the run file names. Money questions are research, not advice. Follow the style rules in CLAUDE.md.
