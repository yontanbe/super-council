"""Evidence gathering: web search, page extraction, stock data, communities, Apify.

Everything fails soft. A broken scraper becomes a note in the evidence pack, not
a crashed council run.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import re
from urllib.parse import quote, urlparse

import httpx

from .config import env, env_int

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


class ScrapeError(RuntimeError):
    pass


def is_public_http(url: str) -> bool:
    """Only plain public http(s) urls. Blocks localhost and private ranges."""
    try:
        u = urlparse(url)
    except ValueError:
        return False
    if u.scheme not in ("http", "https") or not u.hostname:
        return False
    host = u.hostname.lower()
    if host == "localhost" or host.endswith((".local", ".internal")):
        return False
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return True
    return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved)


# ---------------------------------------------------------------- search

def _ddg(query: str, n: int) -> list[dict]:
    try:
        from ddgs import DDGS
    except ImportError:
        from duckduckgo_search import DDGS  # older package name
    with DDGS() as d:
        rows = list(d.text(query, max_results=n))
    return [
        {"title": r.get("title", ""), "url": r.get("href") or r.get("url", ""), "snippet": r.get("body", "")}
        for r in rows
    ]


async def web_search(query: str, n: int = 6) -> list[dict]:
    """Tavily when TAVILY_API_KEY is set, otherwise DuckDuckGo (no key)."""
    key = env("TAVILY_API_KEY")
    if key:
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                r = await c.post(
                    "https://api.tavily.com/search",
                    headers={"Authorization": f"Bearer {key}"},
                    json={"query": query, "max_results": n, "search_depth": "basic"},
                )
            r.raise_for_status()
            rows = r.json().get("results", [])
            return [
                {"title": x.get("title", ""), "url": x.get("url", ""), "snippet": x.get("content", "")}
                for x in rows
            ]
        except Exception:
            pass  # fall back to DuckDuckGo
    try:
        return await asyncio.to_thread(_ddg, query, n)
    except Exception as e:
        raise ScrapeError(f"search failed: {e!r}") from e


# ---------------------------------------------------------------- pages

def _extract(html: str) -> str:
    try:
        import trafilatura

        text = trafilatura.extract(html, include_tables=True, include_comments=False)
        if text:
            return text
    except Exception:
        pass
    text = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


async def fetch_page(url: str, max_chars: int = 6000) -> str:
    """Readable text of a page. Firecrawl when FIRECRAWL_API_KEY is set."""
    if not is_public_http(url):
        raise ScrapeError("blocked or invalid url")
    fc = env("FIRECRAWL_API_KEY")
    if fc:
        try:
            async with httpx.AsyncClient(timeout=60) as c:
                r = await c.post(
                    "https://api.firecrawl.dev/v1/scrape",
                    headers={"Authorization": f"Bearer {fc}"},
                    json={"url": url, "formats": ["markdown"], "onlyMainContent": True},
                )
            r.raise_for_status()
            md = (r.json().get("data") or {}).get("markdown") or ""
            if md:
                return md[:max_chars]
        except Exception:
            pass  # fall back to the local fetcher
    try:
        async with httpx.AsyncClient(timeout=25, follow_redirects=True, headers={"User-Agent": UA}) as c:
            r = await c.get(url)
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise ScrapeError(f"fetch failed: {e!r}") from e
    ctype = r.headers.get("content-type", "")
    if "html" not in ctype and "text" not in ctype:
        raise ScrapeError(f"unsupported content type {ctype}")
    text = await asyncio.to_thread(_extract, r.text)
    return text[:max_chars]


# ---------------------------------------------------------------- stocks

def _fmt(v) -> str:
    if v is None:
        return "n/a"
    if isinstance(v, (int, float)):
        a = abs(v)
        if a >= 1e12:
            return f"{v / 1e12:.2f}T"
        if a >= 1e9:
            return f"{v / 1e9:.2f}B"
        if a >= 1e6:
            return f"{v / 1e6:.2f}M"
        return f"{v:.4g}"
    return str(v)


def _stock_sync(sym: str) -> str:
    import yfinance as yf

    t = yf.Ticker(sym)
    try:
        info = t.info or {}
    except Exception:
        info = {}
    name = info.get("longName") or info.get("shortName") or "name n/a"
    lines = [f"{sym.upper()}: {name} (source: yfinance, unaudited, may be delayed)"]
    fields = [
        ("sector", "Sector"), ("industry", "Industry"), ("currency", "Currency"),
        ("marketCap", "Market cap"), ("trailingPE", "Trailing P/E"), ("forwardPE", "Forward P/E"),
        ("priceToBook", "Price/Book"), ("enterpriseToEbitda", "EV/EBITDA"),
        ("profitMargins", "Profit margin"), ("operatingMargins", "Operating margin"),
        ("revenueGrowth", "Revenue growth (yoy)"), ("earningsGrowth", "Earnings growth (yoy)"),
        ("totalDebt", "Total debt"), ("totalCash", "Total cash"), ("debtToEquity", "Debt/Equity"),
        ("freeCashflow", "Free cash flow"), ("dividendYield", "Dividend yield"),
        ("beta", "Beta"), ("fiftyTwoWeekLow", "52w low"), ("fiftyTwoWeekHigh", "52w high"),
    ]
    for key, label in fields:
        if info.get(key) is not None:
            lines.append(f"{label}: {_fmt(info[key])}")
    try:
        hist = t.history(period="1y")
        if not hist.empty:
            close = hist["Close"]
            last, first = float(close.iloc[-1]), float(close.iloc[0])
            lines.append(
                f"Last close {last:.2f}; 1y change {((last / first) - 1) * 100:.1f} percent; "
                f"1y range {float(close.min()):.2f} to {float(close.max()):.2f}"
            )
    except Exception as e:
        lines.append(f"(price history unavailable: {e!r})")
    try:
        for item in (t.news or [])[:5]:
            c = item.get("content") or item
            title = c.get("title")
            if title:
                lines.append(f"News: {title}")
    except Exception:
        pass
    if len(lines) <= 2:
        lines.append("(little or no data returned, check the ticker; Tel Aviv tickers end with .TA)")
    return "\n".join(lines)


async def stock_snapshot(ticker: str) -> str:
    try:
        return await asyncio.to_thread(_stock_sync, ticker.strip())
    except Exception as e:
        raise ScrapeError(f"stock data failed for {ticker}: {e!r}") from e


# ---------------------------------------------------------------- communities

async def community_search(query: str, n: int = 6, source: str = "hn") -> list[dict]:
    """Hacker News (Algolia, no key) or Reddit public search."""
    async with httpx.AsyncClient(timeout=25, headers={"User-Agent": UA}) as c:
        if source == "reddit":
            r = await c.get(
                f"https://www.reddit.com/search.json?q={quote(query)}&limit={n}&sort=relevance"
            )
            if r.status_code >= 400:
                raise ScrapeError(f"reddit HTTP {r.status_code} (Reddit often blocks cloud IPs)")
            out = []
            for ch in r.json().get("data", {}).get("children", []):
                d = ch.get("data", {})
                out.append({
                    "title": d.get("title", ""),
                    "url": "https://www.reddit.com" + d.get("permalink", ""),
                    "snippet": f"r/{d.get('subreddit')} score {d.get('score')} comments {d.get('num_comments')}. "
                               + (d.get("selftext") or "")[:300],
                })
            return out
        r = await c.get(
            f"https://hn.algolia.com/api/v1/search?query={quote(query)}&tags=story&hitsPerPage={n}"
        )
        if r.status_code >= 400:
            raise ScrapeError(f"hn HTTP {r.status_code}")
        return [
            {
                "title": h.get("title", ""),
                "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                "snippet": f"HN points {h.get('points')} comments {h.get('num_comments')}",
            }
            for h in r.json().get("hits", [])
        ]


# ---------------------------------------------------------------- apify

async def apify_run(actor_id: str, run_input: dict, max_items: int = 50, timeout: int = 120) -> str:
    """Run any Apify actor synchronously and return its dataset items as JSON text."""
    token = env("APIFY_TOKEN")
    if not token:
        raise ScrapeError("APIFY_TOKEN missing")
    actor = actor_id.strip().replace("/", "~")
    async with httpx.AsyncClient(timeout=timeout + 30) as c:
        r = await c.post(
            f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items",
            params={"token": token, "timeout": timeout, "limit": max_items},
            json=run_input,
        )
    if r.status_code >= 400:
        raise ScrapeError(f"apify HTTP {r.status_code}: {r.text[:300]}")
    return json.dumps(r.json(), ensure_ascii=False)[:20000]


# ---------------------------------------------------------------- evidence packs

def _auto_queries(domain: str, question: str, tickers: list[str]) -> list[str]:
    q = question.strip().replace("\n", " ")[:200]
    if domain == "stock":
        if tickers:
            out: list[str] = []
            for t in tickers[:3]:
                out += [f"{t} stock outlook risks", f"{t} latest earnings results guidance"]
            return out[:4]
        return [q]
    if domain == "longterm":
        return [q, f"{q} long term outlook risks"][:2]
    if domain == "product":
        return [f"{q} existing alternatives competitors pricing", f"{q} problems complaints users"]
    return [q]


def _block(n: int, title: str, body: str) -> str:
    return f"[S{n}] {title}\n{body.strip()}"


async def build_evidence(
    domain: str,
    question: str,
    tickers: list[str] | None = None,
    urls: list[str] | None = None,
    research: bool = True,
) -> str:
    """Assemble one numbered evidence pack the whole council reasons over."""
    tickers = [t for t in (tickers or []) if t][:5]
    urls = [u for u in (urls or []) if u][:5]
    limit = env_int("COUNCIL_MAX_EVIDENCE_CHARS", 24000)
    blocks: list[str] = []
    notes: list[str] = []

    snaps = await asyncio.gather(*[stock_snapshot(t) for t in tickers], return_exceptions=True)
    for t, s in zip(tickers, snaps):
        if isinstance(s, Exception):
            notes.append(f"{t}: {s}")
        else:
            blocks.append(_block(len(blocks) + 1, f"STOCK SNAPSHOT {t.upper()}", s))

    page_urls: list[str] = list(urls)
    if research:
        queries = _auto_queries(domain, question, tickers)
        results = await asyncio.gather(*[web_search(q) for q in queries], return_exceptions=True)
        for q, res in zip(queries, results):
            if isinstance(res, Exception):
                notes.append(f"search '{q}': {res}")
                continue
            for row in res[:2]:
                if row["url"] and row["url"] not in page_urls and len(page_urls) < 7:
                    page_urls.append(row["url"])
            snippets = "\n".join(f"- {r['title']}: {r['snippet'][:300]} ({r['url']})" for r in res[:6])
            if snippets:
                blocks.append(_block(len(blocks) + 1, f"SEARCH RESULTS for: {q}", snippets))
        if domain == "product":
            for src in ("hn", "reddit"):
                try:
                    res = await community_search(question[:120], 5, src)
                    lines = "\n".join(f"- {r['title']} ({r['url']}) {r['snippet'][:200]}" for r in res)
                    if lines:
                        blocks.append(_block(len(blocks) + 1, f"COMMUNITY {src.upper()}", lines))
                except Exception as e:
                    notes.append(f"{src}: {e}")

    pages = await asyncio.gather(*[fetch_page(u, 3500) for u in page_urls], return_exceptions=True)
    for u, p in zip(page_urls, pages):
        if isinstance(p, Exception):
            notes.append(f"{u}: {p}")
        elif p:
            blocks.append(_block(len(blocks) + 1, f"PAGE {u}", p))

    pack = "\n\n".join(blocks)
    if notes:
        pack += "\n\nSCRAPER NOTES (things that failed):\n" + "\n".join(f"- {n}" for n in notes)
    if len(pack) > limit:
        pack = pack[:limit] + "\n[evidence truncated]"
    return pack


async def quick_evidence(subquestion: str, max_chars: int | None = None) -> str:
    """Small per sub question pack used by swarm workers."""
    max_chars = max_chars or env_int("COUNCIL_SWARM_EVIDENCE_CHARS", 6000)
    res = await web_search(subquestion, 4)
    blocks = []
    for i, r in enumerate(res, 1):
        blocks.append(f"[S{i}] {r['title']} ({r['url']}): {r['snippet'][:300]}")
    top = [r["url"] for r in res if r["url"]][:2]
    pages = await asyncio.gather(*[fetch_page(u, 2000) for u in top], return_exceptions=True)
    for u, p in zip(top, pages):
        if not isinstance(p, Exception) and p:
            blocks.append(f"PAGE {u}\n{p}")
    return "\n\n".join(blocks)[:max_chars]
