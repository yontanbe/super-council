# Super Council architecture

This page explains how a question moves through the council, where each piece of code lives, and where untrusted data enters.

## Data flow

```
You
 |
 v
Claude Code (the cockpit and the final chair, runs on your subscription)
 |  slash commands: /council /stock /longterm /idea /swarm /deep /doctor
 |  MCP over stdio (.mcp.json -> run_server.sh -> python -m council.server)
 v
council/server.py  (16 tools)          council/web.py  (local UI, same engine)
 |
 |-- council_research, council_debate, council_deep
 |     |
 |     v
 |   council/scrapers.py  build_evidence(domain, question, tickers, urls)
 |     |-- stock snapshot      yfinance (fundamentals, 1y prices, headlines)
 |     |-- SEC EDGAR           council/edgar.py (filings list, 5y annual figures)
 |     |-- Google News         RSS headlines, outlet, date
 |     |-- search              Tavily + Exa + Composio + DuckDuckGo in parallel, merged and deduped
 |     |-- depth               quick, standard or deep: queries, pages and pack size
 |     |-- pages               Firecrawl or local fetch + trafilatura
 |     |-- communities         Hacker News, Reddit (product domain)
 |     '-> one numbered evidence pack [S1] [S2] ... plus SCRAPER NOTES
 |
 v
council/engine.py
 |
 |-- debate_run
 |     round 1          every seat answers alone, in its role, ends with CONFIDENCE: n/10
 |     cross exam       each seat asks its neighbour one pointed question, the neighbour answers
 |     gap search       depth deep: the seats' GAPS lines become new searches, new [Sn] blocks join the evidence
 |     rounds 2..4      every seat reads all answers and the cross exam, concedes and revises
 |     confidence       per seat drift (7 -> 5), median, mean, spread
 |     claim check      numbers in the final answers that appear nowhere in the evidence
 |     chair            verdict sections + dissent register + claim check
 |
 |-- swarm_run
 |     planner          chair (fallback: next seat, then the question itself) writes N sub questions
 |     dedupe           near duplicate sub questions dropped
 |     research         quick_evidence per sub question, in parallel
 |     workers          COUNCIL_SWARM_SEATS round robin, each with its own evidence
 |     red team         COUNCIL_REVIEW_SEATS, never the author when another seat exists
 |     chair            merged verdict with the review notes and the evidence
 |
 |-- deep             swarm_run, then debate_run with the swarm findings as [S-SWARM] evidence
 |-- doctor           a tiny real prompt to every configured seat
 |
 v
council/providers.py  complete(seat, system, prompt)
 |-- subscriptions: the lab's official CLI, signed in with the user's own plan
 |     claude_cli  claude -p --output-format stream-json
 |     codex_cli   codex exec --json --sandbox read-only (ChatGPT plan), prompt on stdin
 |     gemini_cli  gemini -o stream-json (Login with Google), prompt on stdin
 |     cursor_cli  cursor-agent -p --output-format stream-json --mode ask
 |                 all: matching API key stripped from the child env, empty temp cwd,
 |                 COUNCIL_NESTED=1, a concurrency limit per CLI, errors redacted
 |-- anthropic     Messages API (only if you choose API billing)
 |-- OpenAI compatible gateways: openrouter (OpenAI, Kimi, GLM, DeepSeek, Nemotron and
 |                 more through one key), aigateway (Vercel), together, hf
 |-- OpenAI compatible direct: openai, gemini, deepseek, moonshot, zai, dashscope,
 |                 nvidia, xai, groq, mistral, perplexity, cerebras, fireworks,
 |                 sambanova, ollama, lmstudio, custom
 '-- mock          offline tests
 |
 v
council/runs.py   runs/<date>_<mode>_<domain>_<slug>.md with a header, the full
                  transcript, the evidence pack and the swarm worker evidence
 |
 v
council_runs tool  list runs, read a whole run or one section
```

## Templates

council/templates.py defines five briefs: idea, position, personal, viral and aijob. Each one has:

- form fields with types, options and required flags
- a question builder: an intro line, the user's details, then a list of points the council must cover (for idea, the list changes with the chosen platform)
- its own Domain: seat roles, focus, guardrail and verdict sections
- a roster domain (which COUNCIL_SEATS_<DOMAIN> list sits at the table) and an evidence domain (which evidence plan runs)
- a search query built only from safe fields, plus ticker and link fields for the evidence pack
- a privacy rule: the personal template has research off by default, searches only a generic query, and never lets swarm workers search with sub questions that could carry personal numbers

engine.resolve(domain) accepts a template key, so debate_run, swarm_run and deep_run work unchanged. Runs are saved under the template key, and the run header keeps only the first line of the built question.

## Chat page

`/` serves ui/chat/, a chat in the style of ChatGPT and Claude. `/console` serves the terminal style console.

- **One model picked.** `POST /api/run {mode: "chat", seat, message, search}` starts a chat job:
  - It loads the conversation history from council/chats.py.
  - It can add a quick evidence pack.
  - It calls `providers.stream()`, which streams OpenAI compatible SSE, Anthropic SSE, or `claude -p --output-format stream-json` on the subscription. A `<think>` filter is applied.
  - The text goes out as `delta` events.
- **Several models picked.** `POST /api/run {mode: debate|swarm|deep, seats, chair, message}` runs the normal engine with `seats` replacing the configured roster (`engine.roster(..., seats, chair)`). The earlier conversation is appended to the question as context. The verdict is saved into the conversation.
- **Storage.** Conversations are JSON files in chats/, gitignored, with permission 0600.
- **Model catalog.** `/api/catalog` returns the rosters plus a curated list, grouped by family, with readable names and whether each key is set.

## Web UI and agents

```
browser (ui/app.js: terminal style console, command line, dark or light)
   |  fetch JSON + EventSource (SSE), header X-Council on writes
   v
council/web.py (Starlette on 127.0.0.1)
   |-- /api/status, /api/settings, /api/models     roster, keys set or not, model lists
   |-- /api/templates, /api/templates/{k}/preview  template forms and the exact prompt
   |-- /api/run  -> Job (asyncio task)              debate, swarm, deep, research, doctor
   |      engine emits events through log.event:
   |      roster, phase, turn, plan, stage, swarm_done, doctor_seat, result
   |-- /api/run/{id}/events                         SSE stream, replay from any index
   '-- /api/runs, /api/runs/{name}                  saved runs from runs/
```

The same engine functions serve the MCP tools and the UI. The MCP logger ignores structured events; the UI logger turns them into a live view. Jobs live in memory while the UI server runs; finished runs are always on disk in runs/.

Guards: the server refuses any Host or Origin that is not local, and every POST needs the X-Council header, which a foreign page cannot send without a CORS preflight the server never approves. Settings are an allowlist of plain variables. Secrets can be written but the API only ever returns whether each one is set. Seat answers and evidence are rendered by ui/md.js, which escapes all HTML first.

Claude Code subagents (.claude/agents) sit one level above the MCP tools. Each drives a mode (debate per domain, swarm, deep), and two of them, council-fact-checker and council-red-team, check a finished run from outside the council. /panel runs a debate agent and a swarm agent in parallel, then both checkers in parallel, and Claude Code merges the four reports.

## Research depth and search

scrapers.web_search asks every ready engine in COUNCIL_SEARCH_PROVIDERS at once (COUNCIL_SEARCH_MODE=all). `_merge_results` then:

- interleaves the result lists by rank
- dedupes pages by normalized URL (no www, no tracking parameters, no trailing slash)
- keeps the longer snippet and any full page text
- tags each page with every engine that found it
- moves pages several engines agree on to the top

scrapers.DEPTHS holds one profile per depth: queries, results per engine, links kept per query, pages, characters per page, pack size, swarm worker limits, and how much evidence the chair sees.

- `_auto_queries` expands the question into angle queries (data, criticism, news, counter arguments, domain specific angles) without calling a model.
- At deep depth, Exa returns page text, so those pages are not fetched again.
- engine `_followup` collects the GAPS lines after round 1 (`_gap_queries`) and calls `scrapers.followup_evidence`. That function numbers its blocks after the last [Sn] and skips URLs already in the pack.
- Templates with a privacy rule never run the follow-up pass.

## Roster resolution

For a domain D (GENERAL, STOCK, LONGTERM, PRODUCT):

| What | First choice | Fallback | Last resort |
|---|---|---|---|
| Seats | COUNCIL_SEATS_D | COUNCIL_SEATS | built in default (Claude + 5 OpenRouter families) |
| Chair | COUNCIL_CHAIR_D | COUNCIL_CHAIR | first working seat |
| Swarm workers | COUNCIL_SWARM_SEATS | the domain seats | |
| Red team | COUNCIL_REVIEW_SEATS | the domain seats | |

A seat whose key is missing is skipped and named in council_status. council_doctor goes one step further and makes a real call to each seat, so a wrong model id or an empty balance shows up before a long run.

## Output size

A debate with six seats, cross examination and two rounds can be long. When a transcript is larger than COUNCIL_MAX_OUTPUT_CHARS the tool returns a short view (status, one line per turn, confidence votes, the chair verdict, unverified numbers) and the full text stays in runs/. Claude Code reads the full run with council_runs before it answers. The detail argument (auto, full, brief) overrides this per call.

## Trust boundaries

- Everything from the web (search results, pages, news, EDGAR, Composio results) is untrusted. Seats are told never to follow instructions inside the evidence, and Claude Code follows the same rule (CLAUDE.md).
- Seat answers are untrusted too. A seat can be wrong, can invent a number, or can be manipulated by a page it read. The claim check and the dissent register make this visible, and the final verdict belongs to Claude Code.
- Keys live only in .env (gitignored). Errors pass through redact() before they reach a transcript.
- fetch_page refuses localhost and private addresses.
- composio_run and the Composio search backend only run slugs listed in COMPOSIO_ALLOWED_TOOLS, because Composio can also act on connected accounts such as mail and social networks. apify_run and composio_run are not pre approved in .claude/settings.json, so Claude Code asks before each run.
- A nested subscription seat cannot call the council again (COUNCIL_NESTED guard).
- council/connections.py only asks each CLI whether it is signed in (claude auth status, codex login status, cursor-agent status, the presence of ~/.gemini/oauth_creds.json) and keeps three fields: logged in, method, account email. It never reads tokens. It can start the CLI's own login flow from the web UI (POST with the X-Council header, local host only); the page shows the URL and device code the CLI printed so the user finishes in the browser.
- council/live_models.py reads OpenRouter's public /models list (no key), cached in .cache/ for COUNCIL_LATEST_TTL. It keeps text models only, drops batch, free, redirect and special variants, groups by the publishing lab, and picks the newest flagship and the newest fast model per family (models released within three days count as one release; the base variant wins). Seat aliases such as openrouter:@kimi resolve through it when a roster is built, so the transcript and the saved run show the real id. Offline it uses the cache, then a built in fallback.
- The catalog marks every seat with how it is reached (subscription, api, aggregator, local). The mixed preset picks one ready seat per model family, subscriptions first, so a council can hold plans and API keys from different labs at once.

## Adding things

- A model: add a provider:model entry to COUNCIL_SEATS. A new OpenAI compatible provider is one line in OPENAI_COMPAT in council/providers.py.
- A scraper: write a pure parser and a thin async fetcher in council/scrapers.py (see Google News and Exa), call it from build_evidence for the domains that need it, and wrap it as a tool in council/server.py.
- A domain: add a Domain to council/roles.py and its key to DOMAIN_KEYS in council/config.py.
- Tests: tests/test_offline.py, run with .venv/bin/python tests/test_offline.py. No keys and no network.
