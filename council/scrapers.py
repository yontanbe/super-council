"""Evidence gathering: web search (Tavily, Exa, Composio, DuckDuckGo), page
extraction, stock data (yfinance and SEC EDGAR), Google News, communities,
Apify and allowlisted Composio tools.

Everything fails soft. A broken scraper becomes a note in the evidence pack, not
a crashed council run.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import quote, urlparse

import httpx

from . import edgar
from .config import env, env_bool, env_int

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


def _redact(text: str) -> str:
    from .providers import redact  # local import keeps scrapers usable on its own

    return redact(text)


async def _tavily(query: str, n: int) -> list[dict]:
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {env('TAVILY_API_KEY')}"},
            json={"query": query, "max_results": n, "search_depth": "basic"},
        )
    if r.status_code >= 400:
        raise ScrapeError(f"tavily HTTP {r.status_code}")
    return [
        {"title": x.get("title", ""), "url": x.get("url", ""), "snippet": x.get("content", "")}
        for x in r.json().get("results", [])
    ]


def _exa_rows(data: dict) -> list[dict]:
    out = []
    for x in (data or {}).get("results") or []:
        if not isinstance(x, dict):
            continue
        hl = x.get("highlights") or []
        snippet = " ... ".join(h for h in hl if isinstance(h, str)) or (x.get("text") or "")[:600]
        date = (x.get("publishedDate") or "")[:10]
        out.append({
            "title": x.get("title") or "",
            "url": x.get("url") or "",
            "snippet": (f"{date} " if date else "") + snippet,
        })
    return out


async def exa_search(query: str, n: int = 6) -> list[dict]:
    """Exa neural search with highlights. Needs EXA_API_KEY."""
    key = env("EXA_API_KEY")
    if not key:
        raise ScrapeError("EXA_API_KEY missing")
    async with httpx.AsyncClient(timeout=40) as c:
        r = await c.post(
            "https://api.exa.ai/search",
            headers={"x-api-key": key},
            json={
                "query": query,
                "numResults": n,
                "type": env("EXA_SEARCH_TYPE", "auto"),
                "contents": {"highlights": {"maxCharacters": 600}},
            },
        )
    if r.status_code >= 400:
        raise ScrapeError(f"exa HTTP {r.status_code}")
    return _exa_rows(r.json())


async def _ddg_async(query: str, n: int) -> list[dict]:
    return await asyncio.to_thread(_ddg, query, n)


async def _composio_search(query: str, n: int) -> list[dict]:
    slug = env("COMPOSIO_SEARCH_TOOL", "COMPOSIO_SEARCH_WEB")
    data = await composio_execute(slug, {"query": query})
    return _composio_rows(data)[:n]


_SEARCHERS = {
    "tavily": (_tavily, lambda: bool(env("TAVILY_API_KEY"))),
    "exa": (exa_search, lambda: bool(env("EXA_API_KEY"))),
    "composio": (_composio_search, lambda: bool(env("COMPOSIO_API_KEY"))),
    "ddg": (_ddg_async, lambda: True),
}


def _search_order() -> list[str]:
    raw = env("COUNCIL_SEARCH_PROVIDERS", "tavily,exa,composio,ddg")
    return [x.strip().lower() for x in raw.split(",") if x.strip().lower() in _SEARCHERS]


def search_backends() -> list[tuple[str, bool]]:
    """The search chain in order, with whether each backend is ready."""
    return [(name, _SEARCHERS[name][1]()) for name in _search_order()]


async def web_search(query: str, n: int = 6) -> list[dict]:
    """Walk the search chain (COUNCIL_SEARCH_PROVIDERS). The first backend that
    is configured and returns rows wins; DuckDuckGo needs no key."""
    errors: list[str] = []
    for name, ready in search_backends():
        if not ready:
            continue
        fn = _SEARCHERS[name][0]
        try:
            rows = await fn(query, n)
        except Exception as e:
            errors.append(f"{name}: {_redact(str(e))[:160]}")
            continue
        if rows:
            return rows
        errors.append(f"{name}: no results")
    raise ScrapeError("search failed. " + ("; ".join(errors) or "no search backend is configured"))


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


# ---------------------------------------------------------------- news

def _parse_rss(xml_text: str, n: int) -> list[dict]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ScrapeError(f"bad RSS: {e}") from e
    out = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        if not title:
            continue
        source = (item.findtext("source") or "").strip()
        date = (item.findtext("pubDate") or "").strip()
        out.append({
            "title": title,
            "url": (item.findtext("link") or "").strip(),
            "snippet": " ".join(x for x in (source, date) if x),
        })
        if len(out) >= n:
            break
    return out


async def google_news(query: str, n: int = 8) -> list[dict]:
    """Google News RSS, no key. Links are Google redirect pages, so only the
    titles, outlets and dates go into evidence; pages are not fetched."""
    lang = env("COUNCIL_NEWS_LANG", "en-US")
    country = lang.split("-")[-1].upper() if "-" in lang else "US"
    url = (
        f"https://news.google.com/rss/search?q={quote(query)}"
        f"&hl={lang}&gl={country}&ceid={country}:{lang.split('-')[0]}"
    )
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": UA}, follow_redirects=True) as c:
        r = await c.get(url)
    if r.status_code >= 400:
        raise ScrapeError(f"google news HTTP {r.status_code}")
    return _parse_rss(r.text, n)


# ---------------------------------------------------------------- sec edgar

async def edgar_snapshot(ticker: str) -> str:
    """Recent filings and five years of annual figures from SEC EDGAR."""
    try:
        cik = await edgar.lookup_cik(ticker)
    except Exception as e:
        raise ScrapeError(f"EDGAR lookup failed: {e!r}") from e
    if cik is None:
        raise ScrapeError(f"{ticker}: not found in SEC EDGAR (non US listings are not SEC filers)")
    filings_res, facts_res = await asyncio.gather(
        edgar.recent_filings(cik), edgar.company_facts(cik), return_exceptions=True
    )
    lines: list[str] = []
    if isinstance(filings_res, Exception):
        lines.append(f"(filings unavailable: {filings_res})")
        name = ""
    else:
        name, filings = filings_res
        for f in filings:
            period = f" for {f['period']}" if f["period"] else ""
            lines.append(f"Filing {f['form']} filed {f['filed']}{period}: {f['url']}")
    head = f"{ticker.upper()}: {name or 'company'} (SEC CIK {cik}; source: SEC EDGAR, as filed)"
    if isinstance(facts_res, Exception):
        lines.append(f"(annual figures unavailable: {facts_res})")
    else:
        for label, fy, val in facts_res:
            lines.append(f"{label} FY{fy}: {_fmt(val)} USD")
    return "\n".join([head] + lines)


# ---------------------------------------------------------------- composio

DEFAULT_COMPOSIO_TOOLS = (
    "COMPOSIO_SEARCH_WEB,COMPOSIO_SEARCH_NEWS,EXA_SEARCH,TAVILY_MCP_TAVILY_SEARCH,"
    "PERPLEXITYAI_SEARCH,APIFY_RUN_ACTOR_SYNC_GET_DATASET_ITEMS"
)


def composio_allowed() -> set[str]:
    raw = env("COMPOSIO_ALLOWED_TOOLS", DEFAULT_COMPOSIO_TOOLS)
    return {x.strip().upper() for x in raw.split(",") if x.strip()}


async def composio_execute(tool_slug: str, arguments: dict) -> dict:
    """Run one Composio tool through the REST API. Only slugs listed in
    COMPOSIO_ALLOWED_TOOLS run: Composio can also act on connected accounts
    (mail, social), and a research tool must never do that."""
    slug = tool_slug.strip().upper()
    if slug not in composio_allowed():
        raise ScrapeError(f"Composio tool {slug} is not in COMPOSIO_ALLOWED_TOOLS")
    key = env("COMPOSIO_API_KEY")
    if not key:
        raise ScrapeError("COMPOSIO_API_KEY missing")
    base = env("COMPOSIO_API_URL", "https://backend.composio.dev/api/v3.1").rstrip("/")
    body: dict = {"arguments": arguments, "user_id": env("COMPOSIO_USER_ID", "default")}
    if env("COMPOSIO_CONNECTED_ACCOUNT_ID"):
        body["connected_account_id"] = env("COMPOSIO_CONNECTED_ACCOUNT_ID")
    async with httpx.AsyncClient(timeout=90) as c:
        r = await c.post(f"{base}/tools/execute/{slug}", headers={"x-api-key": key}, json=body)
    if r.status_code >= 400:
        raise ScrapeError(_redact(f"composio HTTP {r.status_code}: {r.text[:200]}"))
    data = r.json()
    if isinstance(data, dict) and data.get("successful") is False:
        raise ScrapeError(_redact(f"composio: {str(data.get('error'))[:200]}"))
    return data.get("data", data) if isinstance(data, dict) else {"result": data}


def _composio_rows(data) -> list[dict]:
    """Normalize the search shapes Composio tools return (Exa, Tavily and
    Composio's own web search) into title, url, snippet rows."""
    def find_list(obj, depth=0):
        if depth > 4:
            return None
        if isinstance(obj, list) and obj and isinstance(obj[0], dict) and any(
            k in obj[0] for k in ("url", "link")
        ):
            return obj
        if isinstance(obj, dict):
            for k in ("results", "citations", "organic_results", "items", "data", "response_data"):
                if k in obj:
                    found = find_list(obj[k], depth + 1)
                    if found:
                        return found
        return None

    rows = find_list(data) or []
    out = []
    for x in rows:
        hl = x.get("highlights")
        snippet = (
            " ... ".join(h for h in hl if isinstance(h, str)) if isinstance(hl, list) else ""
        ) or x.get("content") or x.get("snippet") or x.get("text") or ""
        out.append({
            "title": x.get("title") or "",
            "url": x.get("url") or x.get("link") or "",
            "snippet": str(snippet)[:600],
        })
    return out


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
    cap = env_int("COUNCIL_MAX_BLOCK_CHARS", 5000)
    body = body.strip()
    if len(body) > cap:
        body = body[:cap] + " [block truncated]"
    return f"[S{n}] {title}\n{body}"


def _news_lines(rows: list[dict]) -> str:
    return "\n".join(f"- {r['title']} ({r['snippet']})" for r in rows)


async def build_evidence(
    domain: str,
    question: str,
    tickers: list[str] | None = None,
    urls: list[str] | None = None,
    research: bool = True,
    news: bool | None = None,
) -> str:
    """Assemble one numbered evidence pack the whole council reasons over.
    news forces Google News on or off for this pack (None: domain default)."""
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

    money = domain in ("stock", "longterm")
    if tickers and money and env_bool("COUNCIL_EDGAR", True):
        secs = await asyncio.gather(*[edgar_snapshot(t) for t in tickers], return_exceptions=True)
        for t, s in zip(tickers, secs):
            if isinstance(s, Exception):
                notes.append(f"EDGAR {t}: {s}")
            else:
                blocks.append(_block(len(blocks) + 1, f"SEC EDGAR {t.upper()}", s))

    news_on = env_bool("COUNCIL_NEWS", True) and news is not False
    news_jobs: list[tuple[str, str]] = []
    if news_on and research:
        if tickers and money:
            news_jobs += [(f"NEWS {t.upper()}", f"{t} stock") for t in tickers[:3]]
        elif news or money or domain == "product" or env_bool("COUNCIL_NEWS_GENERAL", False):
            news_jobs.append(("NEWS", question.strip().replace("\n", " ")[:120]))
    if news_jobs:
        news = await asyncio.gather(*[google_news(q, 6) for _, q in news_jobs], return_exceptions=True)
        for (title, q), res in zip(news_jobs, news):
            if isinstance(res, Exception):
                notes.append(f"news '{q}': {res}")
            elif res:
                blocks.append(_block(len(blocks) + 1, f"{title} (Google News headlines)", _news_lines(res)))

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
