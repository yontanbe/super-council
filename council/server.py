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

from . import engine, scrapers
from .config import configured_chair, configured_seats, env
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

    return log


def _rows(rows: list[dict]) -> str:
    if not rows:
        return "No results."
    return "\n".join(f"- {r['title']}\n  {r['url']}\n  {r['snippet'][:300]}" for r in rows)


@mcp.tool()
async def council_status() -> str:
    """Show which council seats are active, which are skipped and why, the chair, and which scrapers are enabled."""
    _guard()
    lines = ["Seats:"]
    for s in configured_seats():
        problem = credential_problem(s.provider)
        lines.append(f"- {s.id}: {'ready' if problem is None else 'SKIPPED, ' + problem}")
    chair = configured_chair()
    lines.append(f"Chair: {chair.id if chair else 'first working seat'}")
    lines.append(
        "Scrapers: search via " + ("Tavily" if env("TAVILY_API_KEY") else "DuckDuckGo (no key)")
        + "; pages via " + ("Firecrawl" if env("FIRECRAWL_API_KEY") else "local fetch")
        + "; Apify " + ("on" if env("APIFY_TOKEN") else "off")
    )
    lines.append("Providers understood: " + ", ".join(known_providers()))
    return "\n".join(lines)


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
) -> str:
    """Run the full council. Every seat (Claude, OpenAI, Gemini, OpenRouter, Hugging Face and more) answers
    independently, then reads the others and revises. Domain is one of: general, stock, longterm, product.
    tickers is a comma separated list for stock and longterm. urls are extra pages to read. research gathers
    web evidence first. Returns the full transcript so you can check it before giving a verdict."""
    _guard()
    log = _logger(ctx)
    key = engine.domain_key(domain)
    await log("gathering evidence")
    evidence = await scrapers.build_evidence(key, question, _csv(tickers), _csv(urls), research=research)
    return await engine.debate(question, key, rounds, evidence, synthesize, log)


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
) -> str:
    """Swarm mode for breadth. The chair splits the question into sub questions, many workers research them in
    parallel across all models (each with its own web research), then the chair merges everything. Set review
    to true for a red team pass where another seat critiques every report."""
    _guard()
    log = _logger(ctx)
    key = engine.domain_key(domain)
    evidence = ""
    if tickers or urls:
        evidence = await scrapers.build_evidence(key, question, _csv(tickers), _csv(urls), research=False)
    return await engine.swarm(question, key, workers, evidence, research, review, True, log)


@mcp.tool()
async def council_research(
    question: str, domain: str = "general", tickers: str = "", urls: str = "", research: bool = True
) -> str:
    """Only gather the numbered evidence pack (search, pages, stock snapshots, communities). No models are called."""
    _guard()
    key = engine.domain_key(domain)
    return await scrapers.build_evidence(key, question, _csv(tickers), _csv(urls), research=research) or "No evidence gathered."


@mcp.tool()
async def web_search(query: str, n: int = 6) -> str:
    """Search the web (Tavily if configured, else DuckDuckGo)."""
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
async def list_provider_models(provider: str) -> str:
    """List the model ids a provider key can use, so you can fill COUNCIL_SEATS with current names."""
    _guard()
    return "\n".join(await list_models(provider))


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
