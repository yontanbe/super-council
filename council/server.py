"""MCP server. Claude Code connects here and sees every council tool."""
from __future__ import annotations

import json
import os
import re
import warnings

try:  # mcp 1.x
    from mcp.server.fastmcp import Context, FastMCP
except ModuleNotFoundError:  # mcp 2.x renamed FastMCP to MCPServer
    from mcp.server.mcpserver import Context, MCPServer as FastMCP

from . import connections, engine, live_models, runs, scrapers, templates
from .config import DOMAIN_KEYS, env, resolve_roster
from .providers import credential_problem, known_providers, list_models

warnings.filterwarnings("ignore", message=".*logging capability is deprecated.*")

mcp = FastMCP("super-council")


def _guard() -> None:
    # A nested claude seat must never call back into the council.
    if os.getenv("COUNCIL_NESTED") == "1":
        raise RuntimeError("Council tools are disabled inside nested council seats.")


def _csv(raw: str) -> list[str]:
    return [x.strip() for x in re.split(r"[,\s]+", raw or "") if x.strip()]


def _logger(ctx: Context):
    async def log(msg: str) -> None:
        try:
            await ctx.info(msg)
        except Exception:
            pass

    async def progress(done: int, total: int) -> None:
        try:
            await ctx.report_progress(done, total)
        except Exception:
            pass

    log.progress = progress  # type: ignore[attr-defined]
    return log


def _rows(rows: list[dict]) -> str:
    if not rows:
        return "No results."
    return "\n".join(f"- {r['title']}" + (f" [{', '.join(r['engines'])}]" if r.get("engines") else "")
                     + f"\n  {r['url']}\n  {r['snippet'][:300]}" for r in rows)


def _seat_line(s) -> str:
    problem = credential_problem(s.provider)
    return f"  - {s.id}: {'ready' if problem is None else 'SKIPPED, ' + problem}"


@mcp.tool()
async def council_status() -> str:
    """Show the roster for every domain (which seats are active, which are skipped and why, the chair, swarm
    workers and reviewers) and which scrapers are enabled. No model is called."""
    _guard()
    rosters = {d: resolve_roster(d) for d in DOMAIN_KEYS}
    lines: list[str] = []
    same = len({(r.seats, r.chair) for r in rosters.values()}) == 1
    groups = [("all domains", rosters["general"])] if same else [(d, r) for d, r in rosters.items()]
    for name, r in groups:
        lines.append(f"Roster for {name} (seats from {r.sources['seats']}):")
        lines += [_seat_line(s) for s in r.seats]
        if r.chair:
            p = credential_problem(r.chair.provider)
            lines.append(f"  Chair: {r.chair.id} ({'ready' if p is None else 'SKIPPED, ' + p}; from {r.sources['chair']})")
        else:
            lines.append("  Chair: first working seat")
    g = rosters["general"]
    lines.append(f"Swarm workers ({g.sources['swarm']}):")
    lines += [_seat_line(s) for s in g.swarm_seats]
    lines.append(f"Red team reviewers ({g.sources['review']}):")
    lines += [_seat_line(s) for s in g.review_seats]
    chain = ", ".join(f"{n}{'' if ok else ' (no key)'}" for n, ok in scrapers.search_backends())
    lines.append("Scrapers:")
    lines.append(f"  - search engines ({'all at once, merged' if scrapers.search_mode() == 'all' else 'first that answers'}): "
                 f"{chain or 'empty, check COUNCIL_SEARCH_PROVIDERS'}")
    lines.append(f"  - research depth: {scrapers.depth_key()} (quick, standard or deep; council_deep always deep)")
    lines.append("  - pages: " + ("Firecrawl, local fallback" if env("FIRECRAWL_API_KEY") else "local fetch"))
    lines.append("  - stocks: yfinance; SEC EDGAR " + ("off" if env("COUNCIL_EDGAR") in ("0", "false") else "on")
                 + ("" if env("EDGAR_USER_AGENT") else " (set EDGAR_USER_AGENT to your name and email)"))
    lines.append("  - Google News: " + ("off" if env("COUNCIL_NEWS") in ("0", "false") else "on"))
    lines.append("  - communities: Hacker News, Reddit")
    lines.append("  - Apify: " + ("on" if env("APIFY_TOKEN") else "off"))
    lines.append("  - Composio: " + (f"on, allowed tools: {', '.join(sorted(scrapers.composio_allowed()))}"
                                     if env("COMPOSIO_API_KEY") else "off"))
    lines.append("Cross examination by default: " + ("on" if env("COUNCIL_CROSS_EXAM") in ("1", "true", "yes", "on") else "off"))
    if any(s.model.startswith("@") for r in rosters.values() for s in list(r.seats) + list(r.swarm_seats)
           + list(r.review_seats) + ([r.chair] if r.chair else [])):
        await live_models.ensure()
        lines.append("Model aliases resolve to the newest version on every run:")
        seen = set()
        for r in rosters.values():
            for s in list(r.seats) + ([r.chair] if r.chair else []) + list(r.swarm_seats) + list(r.review_seats):
                if s.model.startswith("@") and s.id not in seen:
                    seen.add(s.id)
                    lines.append(f"  - {s.id} -> {live_models.resolve_seat(s).id}")
    lines.append("Subscriptions (each CLI logged in with its own plan) and API keys:")
    lines += connections.summary_lines(await connections.all_status())
    lines.append("Providers understood: " + ", ".join(known_providers()))
    return "\n".join(lines)


@mcp.tool()
async def council_doctor(domain: str = "", scrapers_check: bool = False) -> str:
    """Ping every configured seat with a tiny real prompt and report latency or the exact failure reason
    (wrong key, wrong model id, no credit). Each ping is a real call: claude_cli seats count against the
    subscription. Set scrapers_check true to also test search backends, Google News and SEC EDGAR."""
    _guard()
    return await engine.doctor(domain, scrapers_check)


@mcp.tool()
async def council_debate(
    question: str,
    ctx: Context,
    domain: str = "general",
    rounds: int = 2,
    tickers: str = "",
    urls: str = "",
    research: bool = True,
    synthesize: bool = True,
    cross_exam: bool | None = None,
    detail: str = "auto",
    depth: str = "",
) -> str:
    """Run the full council. Every seat (Claude, OpenAI, Kimi, GLM, DeepSeek, Nemotron, Gemini, Hugging Face and
    more) answers independently, then reads the others and revises. cross_exam makes every seat put one pointed
    question to another seat, which must answer, before the revision round (default from COUNCIL_CROSS_EXAM).
    Domain is one of: general, stock, longterm, product. tickers is a comma separated list for stock and longterm.
    urls are extra pages to read. research gathers web evidence first. detail is auto, full or brief: long
    transcripts are shortened automatically and the full one is saved under runs/ (read it with council_runs). depth is quick, standard or deep (empty: COUNCIL_RESEARCH_DEPTH): how many queries and pages the research covers. Every configured search engine (Tavily, Exa, Composio, DuckDuckGo) is asked and the results merged. At
    depth deep the seats' reported gaps get a second research pass before the revision round."""
    _guard()
    log = _logger(ctx)
    key = engine.domain_key(domain)
    dk = scrapers.depth_key(depth)
    await log(f"gathering evidence ({dk})")
    evidence = await scrapers.build_evidence(key, question, _csv(tickers), _csv(urls), research=research, depth=dk)
    return await engine.debate(question, key, rounds, evidence, synthesize, log, cross_exam, detail, dk,
                               followup=research and dk == "deep")


@mcp.tool()
async def council_swarm(
    question: str,
    ctx: Context,
    domain: str = "general",
    workers: int = 8,
    tickers: str = "",
    urls: str = "",
    research: bool = True,
    review: bool = False,
    detail: str = "auto",
    depth: str = "",
) -> str:
    """Swarm mode for breadth. The chair splits the question into sub questions, many workers (COUNCIL_SWARM_SEATS,
    or the domain seats) research them in parallel, each with its own web research, then the chair merges
    everything. Set review to true for a red team pass where another seat critiques every report. depth is quick, standard or deep (empty: COUNCIL_RESEARCH_DEPTH): how many queries and pages the research covers. Every configured search engine (Tavily, Exa, Composio, DuckDuckGo) is asked and the results merged."""
    _guard()
    log = _logger(ctx)
    key = engine.domain_key(domain)
    dk = scrapers.depth_key(depth)
    evidence = ""
    if tickers or urls:
        evidence = await scrapers.build_evidence(key, question, _csv(tickers), _csv(urls), research=False, depth=dk)
    return await engine.swarm(question, key, workers, evidence, research, review, True, log, detail, dk)


@mcp.tool()
async def council_deep(
    question: str,
    ctx: Context,
    domain: str = "general",
    workers: int = 6,
    rounds: int = 2,
    tickers: str = "",
    urls: str = "",
    review: bool = True,
    cross_exam: bool = True,
    detail: str = "auto",
) -> str:
    """Deepest mode: a swarm maps the question first, then the full council debates with the swarm findings added
    to the evidence pack (with cross examination). Research runs at depth deep: every search engine, up to 8 queries
    and 16 pages, then a second research pass on the gaps the seats report. Costs roughly a swarm plus a debate.
    Use for important questions."""
    _guard()
    log = _logger(ctx)
    key = engine.domain_key(domain)
    await log("gathering evidence (deep)")
    evidence = await scrapers.build_evidence(key, question, _csv(tickers), _csv(urls), research=True, depth="deep")
    return await engine.deep(question, key, workers, rounds, evidence, True, review, cross_exam, log, detail, "deep")


@mcp.tool()
async def council_runs(action: str = "list", name: str = "", section: str = "", n: int = 20,
                       max_chars: int = 20000) -> str:
    """Saved runs. action list shows recent runs (name, date, mode, domain, question). action read with a name
    returns that run; add section (for example Chair synthesis, Round 2, Cross examination, Evidence pack) to
    read only that part."""
    _guard()
    if action == "read":
        if not name:
            return "Give the run name from council_runs list."
        try:
            return runs.read_run(name, section, max_chars)
        except (ValueError, FileNotFoundError) as e:
            return str(e)
    rows = runs.list_runs(n)
    if not rows:
        return "No saved runs yet."
    return "\n".join(
        f"- {r['name']} | {r.get('date', '')} | {r.get('mode', '')} | {r.get('domain', '')} | "
        f"{r.get('question', '')[:80]} | {r['kb']} KB"
        for r in rows
    )


@mcp.tool()
async def list_templates() -> str:
    """List the council templates (ready made briefs with their own roles and verdict sections) and their fields."""
    _guard()
    out = []
    for t in templates.TEMPLATES.values():
        fields = ", ".join(f"{f.key}{'*' if f.required else ''}" + (f" [{'|'.join(f.options)}]" if f.options else "")
                           for f in t.fields)
        out.append(f"- {t.key}: {t.title}. {t.tagline}\n  fields (* required): {fields}\n  default mode {t.default_mode}, "
                   f"roster {t.roster_domain}" + (f"\n  privacy: {t.privacy_note}" if t.privacy_note else ""))
    return "\n".join(out)


@mcp.tool()
async def council_template(
    template: str,
    ctx: Context,
    inputs_json: str = "{}",
    mode: str = "",
    rounds: int = 0,
    workers: int = 6,
    research: bool | None = None,
    cross_exam: bool = True,
    detail: str = "auto",
    depth: str = "",
) -> str:
    """Run a council template: idea (evaluate a new mobile, web, Web3 or AI idea), position (review a stock position
    you hold), personal (your own financial situation), viral (fact check a viral claim), aijob (will AI replace my
    job). inputs_json is a JSON object with the template fields (see list_templates). mode is debate, swarm, deep or
    research (default: the template default). Each template has its own seat roles and verdict sections. depth is quick, standard or deep (empty: COUNCIL_RESEARCH_DEPTH): how many queries and pages the research covers. Every configured search engine (Tavily, Exa, Composio, DuckDuckGo) is asked and the results merged."""
    _guard()
    t = templates.get(template)
    if not t:
        return "Unknown template. Use one of: " + ", ".join(templates.TEMPLATES)
    log = _logger(ctx)
    try:
        return await templates.run(t, json.loads(inputs_json or "{}"), mode, rounds, workers, research, True,
                                   cross_exam, log, detail, depth)
    except ValueError as e:
        return str(e)


@mcp.tool()
async def council_research(
    question: str, domain: str = "general", tickers: str = "", urls: str = "", research: bool = True, depth: str = ""
) -> str:
    """Only gather the numbered evidence pack (search, pages, stock snapshots, SEC EDGAR, Google News,
    communities). No models are called. depth is quick, standard or deep (empty: COUNCIL_RESEARCH_DEPTH): how many queries and pages the research covers. Every configured search engine (Tavily, Exa, Composio, DuckDuckGo) is asked and the results merged."""
    _guard()
    key = engine.domain_key(domain)
    return await scrapers.build_evidence(key, question, _csv(tickers), _csv(urls), research=research,
                                         depth=depth) or "No evidence gathered."


@mcp.tool()
async def web_search(query: str, n: int = 6) -> str:
    """Search the web with every configured engine at once (Tavily, Exa, Composio, DuckDuckGo) and merge the results.
    Each result lists the engines that found it."""
    _guard()
    return _rows(await scrapers.web_search(query, n))


@mcp.tool()
async def fetch_page(url: str, max_chars: int = 6000) -> str:
    """Fetch a public web page and return its readable text."""
    _guard()
    return await scrapers.fetch_page(url, max_chars)


@mcp.tool()
async def stock_snapshot(ticker: str) -> str:
    """Fundamentals, price history summary and recent headlines for a ticker (yfinance). Tel Aviv tickers end with .TA."""
    _guard()
    return await scrapers.stock_snapshot(ticker)


@mcp.tool()
async def sec_filings(ticker: str) -> str:
    """Recent 10-K, 10-Q and 8-K filings with links, plus five years of revenue, net income, operating cash flow
    and debt as filed with the SEC (US listed companies only)."""
    _guard()
    return await scrapers.edgar_snapshot(ticker)


@mcp.tool()
async def google_news(query: str, n: int = 8) -> str:
    """Recent news headlines from Google News (title, outlet, date). No key needed."""
    _guard()
    return _rows(await scrapers.google_news(query, n))


@mcp.tool()
async def community_search(query: str, source: str = "hn", n: int = 6) -> str:
    """Search Hacker News (source hn) or Reddit (source reddit) for what real users say."""
    _guard()
    return _rows(await scrapers.community_search(query, n, source))


@mcp.tool()
async def apify_run(actor_id: str, run_input_json: str = "{}", max_items: int = 50) -> str:
    """Run any Apify actor (for example a LinkedIn, Maps or social scraper) and return its dataset items. Costs Apify credits."""
    _guard()
    return await scrapers.apify_run(actor_id, json.loads(run_input_json or "{}"), max_items)


@mcp.tool()
async def composio_run(tool_slug: str, arguments_json: str = "{}") -> str:
    """Run one Composio tool (for example EXA_SEARCH, PERPLEXITYAI_SEARCH, COMPOSIO_SEARCH_NEWS). Only slugs in
    COMPOSIO_ALLOWED_TOOLS run, because Composio can also act on connected accounts. May cost credits."""
    _guard()
    data = await scrapers.composio_execute(tool_slug, json.loads(arguments_json or "{}"))
    return json.dumps(data, ensure_ascii=False)[:20000]


@mcp.tool()
async def list_provider_models(provider: str, latest: bool = False) -> str:
    """List the model ids a provider key can use, so you can fill COUNCIL_SEATS with current names. For openrouter the
    list is the live public one, newest first. latest true gives one line per family: the newest flagship and fast
    model with release date and price, and the @alias that always points at it (for example openrouter:@kimi)."""
    _guard()
    if latest:
        await live_models.ensure()
        return "Newest per family on OpenRouter (seat syntax openrouter:@family or openrouter:@family-fast):\n" + \
            "\n".join(live_models.summary_lines())
    return "\n".join(await list_models(provider))


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
