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
from datetime import datetime
from urllib.parse import parse_qsl, quote, urlencode, urlparse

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
        row = {
            "title": x.get("title") or "",
            "url": x.get("url") or "",
            "snippet": (f"{date} " if date else "") + snippet,
        }
        if isinstance(x.get("text"), str) and len(x["text"]) > 400:
            row["content"] = x["text"]  # full page text: no second fetch needed
        out.append(row)
    return out


async def exa_search(query: str, n: int = 6, text_chars: int = 0) -> list[dict]:
    """Exa neural search with highlights. Needs EXA_API_KEY. With text_chars
    it also returns the page text, so the page does not have to be fetched."""
    key = env("EXA_API_KEY")
    if not key:
        raise ScrapeError("EXA_API_KEY missing")
    contents: dict = {"highlights": {"maxCharacters": 600}}
    if text_chars:
        contents["text"] = {"maxCharacters": int(text_chars)}
    async with httpx.AsyncClient(timeout=60 if text_chars else 40) as c:
        r = await c.post(
            "https://api.exa.ai/search",
            headers={"x-api-key": key},
            json={"query": query, "numResults": n, "type": env("EXA_SEARCH_TYPE", "auto"), "contents": contents},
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


async def _mock_search(engine: str, query: str, n: int) -> list[dict]:
    """Offline search for demos and tests (COUNCIL_MOCK_SEARCH=1). Two fake
    engines that overlap on some pages, so merging is visible."""
    await asyncio.sleep(0.05)
    words = re.sub(r"[^\w ]", "", query.lower()).split()[:6]
    slug = "-".join(words[:3]) + "-" + format(sum(map(ord, query)) * 7919 % 99991, "05d")  # unique per query
    base = ["report", "study", "analysis", "review", "data", "news", "forum", "guide", "faq", "blog"]
    start = 0 if engine == "mockweb" else 2
    rows = []
    for i in range(start, min(start + n, len(base))):
        kind = base[i]
        url = f"https://{kind}.example.org/{slug}"
        rows.append({
            "title": f"{kind.title()}: {' '.join(words[:5])}",
            "url": url,
            "snippet": f"Mock {kind} about {' '.join(words[:5])}. Revenue grew 24% while margins reached 22%.",
            "content": f"MOCK PAGE ({kind}) for the query: {query}\n\n" + (
                f"This {kind} discusses {' '.join(words)}. Revenue grew 24% year over year and the operating "
                "margin reached 22%. Critics point to customer concentration and rising competition. ") * 4,
        })
    return rows


_SEARCHERS = {
    "tavily": (_tavily, lambda: bool(env("TAVILY_API_KEY"))),
    "exa": (exa_search, lambda: bool(env("EXA_API_KEY"))),
    "composio": (_composio_search, lambda: bool(env("COMPOSIO_API_KEY"))),
    "ddg": (_ddg_async, lambda: True),
    "mockweb": (lambda q, n: _mock_search("mockweb", q, n), lambda: env("COUNCIL_MOCK_SEARCH") == "1"),
    "mockexa": (lambda q, n: _mock_search("mockexa", q, n), lambda: env("COUNCIL_MOCK_SEARCH") == "1"),
}


def _search_order() -> list[str]:
    raw = env("COUNCIL_SEARCH_PROVIDERS", "tavily,exa,composio,ddg")
    return [x.strip().lower() for x in raw.split(",") if x.strip().lower() in _SEARCHERS]


def search_backends() -> list[tuple[str, bool]]:
    """The search chain in order, with whether each backend is ready."""
    return [(name, _SEARCHERS[name][1]()) for name in _search_order()]


_TRACKING = re.compile(r"^(utm_\w+|fbclid|gclid|mc_cid|mc_eid|ref|ref_src|igshid|si)$", re.I)


def _norm_url(url: str) -> str:
    """A comparable form of a URL: no scheme, no www, no trackers, no fragment
    or trailing slash. Used only to spot the same page found twice."""
    try:
        u = urlparse(url.strip())
    except ValueError:
        return url.strip().lower()
    host = (u.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    query = urlencode([(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True) if not _TRACKING.match(k)])
    path = u.path.rstrip("/") or ""
    return f"{host}{path}" + (f"?{query}" if query else "")


def _merge_results(lists: list[tuple[str, list[dict]]], n: int) -> list[dict]:
    """Merge results from several engines. Round robin by rank so every engine
    gets a say, the same page found twice is kept once with every engine that
    found it, and pages several engines agree on move to the front."""
    merged: dict[str, dict] = {}
    order: list[str] = []
    depth = max((len(rows) for _, rows in lists), default=0)
    for rank in range(depth):
        for engine, rows in lists:
            if rank >= len(rows):
                continue
            row = rows[rank]
            url = (row.get("url") or "").strip()
            if not url:
                continue
            key = _norm_url(url)
            if key in merged:
                m = merged[key]
                if engine not in m["engines"]:
                    m["engines"].append(engine)
                if len(row.get("snippet") or "") > len(m.get("snippet") or ""):
                    m["snippet"] = row["snippet"]
                if row.get("content") and not m.get("content"):
                    m["content"] = row["content"]
                continue
            merged[key] = {**row, "engines": [engine]}
            order.append(key)
    rows = [merged[k] for k in order]
    first_pos = {k: i for i, k in enumerate(order)}
    rows.sort(key=lambda r: (-len(r["engines"]), first_pos[_norm_url(r["url"])]))
    return rows[:n]


def search_mode() -> str:
    return "first" if env("COUNCIL_SEARCH_MODE", "all").lower() == "first" else "all"


async def _call_engine(name: str, query: str, n: int, text_chars: int) -> list[dict]:
    fn = _SEARCHERS[name][0]
    if name == "exa" and text_chars:
        return await fn(query, n, text_chars)
    return await fn(query, n)


async def web_search(query: str, n: int = 6, text_chars: int = 0) -> list[dict]:
    """Search the web with every configured engine (COUNCIL_SEARCH_MODE=all,
    the default): Tavily, Exa, Composio and DuckDuckGo run in parallel and
    their results are merged. COUNCIL_SEARCH_MODE=first keeps the old chain,
    where the first engine that answers wins. DuckDuckGo needs no key."""
    ready = [name for name, ok in search_backends() if ok]
    errors: list[str] = []
    if search_mode() == "first":
        for name in ready:
            try:
                rows = await _call_engine(name, query, n, text_chars)
            except Exception as e:
                errors.append(f"{name}: {_redact(str(e))[:160]}")
                continue
            if rows:
                return [{**r, "engines": [name]} for r in rows]
            errors.append(f"{name}: no results")
        raise ScrapeError("search failed. " + ("; ".join(errors) or "no search backend is configured"))
    results = await asyncio.gather(*[_call_engine(name, query, n, text_chars) for name in ready], return_exceptions=True)
    lists: list[tuple[str, list[dict]]] = []
    for name, res in zip(ready, results):
        if isinstance(res, Exception):
            errors.append(f"{name}: {_redact(str(res))[:160]}")
        elif res:
            lists.append((name, res))
        else:
            errors.append(f"{name}: no results")
    if not lists:
        raise ScrapeError("search failed. " + ("; ".join(errors) or "no search backend is configured"))
    return _merge_results(lists, n * max(1, len(lists)))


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

# ---------------------------------------------------------------- research depth

DEPTHS: dict[str, dict[str, int]] = {
    #               search                         pages                  pack     swarm worker                       chair
    "quick":    dict(queries=1, per_engine=5, links=2, pages=4, page_chars=2500, pack=16000,
                     w_results=4, w_pages=1, w_page_chars=1500, w_pack=5000, synth=6000),
    "standard": dict(queries=4, per_engine=8, links=3, pages=8, page_chars=4000, pack=32000,
                     w_results=6, w_pages=2, w_page_chars=2500, w_pack=8000, synth=10000),
    "deep":     dict(queries=8, per_engine=10, links=3, pages=16, page_chars=7000, pack=70000,
                     w_results=8, w_pages=4, w_page_chars=4000, w_pack=16000, synth=20000),
}


def depth_key(depth: str | None = None) -> str:
    """quick, standard or deep. Empty means COUNCIL_RESEARCH_DEPTH (default standard)."""
    d = (depth or env("COUNCIL_RESEARCH_DEPTH", "standard") or "standard").strip().lower()
    return d if d in DEPTHS else "standard"


def profile(depth: str | None = None) -> dict[str, int]:
    return DEPTHS[depth_key(depth)]


def _auto_queries(domain: str, question: str, tickers: list[str], max_q: int = 4) -> list[str]:
    """Search queries for the evidence pack. Each extra query looks at the
    question from another angle (data, criticism, news), without calling a model."""
    q = question.strip().replace("\n", " ")[:200]
    year = datetime.now().year
    if domain == "stock" and tickers:
        angles = ["stock outlook risks", "latest earnings results guidance", "competition market share",
                  "valuation analysis", "bear case risks short thesis", f"news {year}",
                  "management strategy guidance", "analyst price target downgrade"]
        out = [f"{t} {a}" for a in angles for t in tickers[:3]]
    elif domain == "longterm":
        out = [q, f"{q} long term outlook risks", f"{q} historical returns data", f"{q} fees costs taxes",
               f"{q} criticism risks drawdown", f"{q} research study", f"{q} latest news {year}", f"{q} expert analysis"]
    elif domain == "product":
        out = [f"{q} existing alternatives competitors pricing", f"{q} problems complaints users",
               f"{q} market size data", f"{q} reviews reddit", f"{q} startup funding", f"{q} latest news {year}",
               f"{q} why startups failed", f"{q} how people solve this today"]
    else:
        out = [q, f"{q} research study evidence", f"{q} data statistics", f"{q} criticism problems",
               f"{q} latest news {year}", f"{q} expert analysis", f"{q} counter arguments", f"{q} explained"]
    seen, uniq = set(), []
    for x in out:
        if x.lower() not in seen:
            seen.add(x.lower())
            uniq.append(x)
    return uniq[: max(1, max_q)]


def _block(n: int | str, title: str, body: str, cap: int | None = None) -> str:
    cap = cap or env_int("COUNCIL_MAX_BLOCK_CHARS", 5000)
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
    depth: str | None = None,
) -> str:
    """Assemble one numbered evidence pack the whole council reasons over.
    news forces Google News on or off for this pack (None: domain default).
    depth (quick, standard, deep) sets how many queries, engines' results and
    pages go in; every configured search engine is asked (COUNCIL_SEARCH_MODE)."""
    P = profile(depth)
    deep = depth_key(depth) == "deep"
    tickers = [t for t in (tickers or []) if t][:5]
    urls = [u for u in (urls or []) if u][:5]
    limit = P["pack"]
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
    contents: dict[str, str] = {}
    if research:
        queries = _auto_queries(domain, question, tickers, P["queries"])
        results = await asyncio.gather(
            *[web_search(q, P["per_engine"], P["page_chars"] if deep else 0) for q in queries], return_exceptions=True)
        for q, res in zip(queries, results):
            if isinstance(res, Exception):
                notes.append(f"search '{q}': {res}")
                continue
            for row in res[: P["links"]]:
                if row["url"] and row["url"] not in page_urls and len(page_urls) < P["pages"]:
                    page_urls.append(row["url"])
                if row.get("content"):
                    contents.setdefault(row["url"], row["content"])
            engines = sorted({e for r in res for e in r.get("engines", [])})
            snippets = "\n".join(
                f"- {r['title']}: {r['snippet'][:300]} ({r['url']})" + (f" [{', '.join(r['engines'])}]" if r.get("engines") else "")
                for r in res[:10])
            if snippets:
                blocks.append(_block(len(blocks) + 1, f"SEARCH RESULTS ({', '.join(engines) or 'web'}) for: {q}", snippets))
        if domain == "product":
            for src in ("hn", "reddit"):
                try:
                    res = await community_search(question[:120], 5, src)
                    lines = "\n".join(f"- {r['title']} ({r['url']}) {r['snippet'][:200]}" for r in res)
                    if lines:
                        blocks.append(_block(len(blocks) + 1, f"COMMUNITY {src.upper()}", lines))
                except Exception as e:
                    notes.append(f"{src}: {e}")

    blocks += await _page_blocks(page_urls, contents, P["page_chars"], len(blocks) + 1, notes)

    pack = "\n\n".join(blocks)
    if notes:
        pack += "\n\nSCRAPER NOTES (things that failed):\n" + "\n".join(f"- {n}" for n in notes)
    if len(pack) > limit:
        pack = pack[:limit] + "\n[evidence truncated]"
    return pack


async def _page_blocks(urls: list[str], contents: dict[str, str], chars: int, start: int, notes: list[str],
                       prefix: str = "PAGE") -> list[str]:
    """Numbered page blocks. Pages a search engine already returned in full
    (Exa with text) are used as is; the rest are fetched."""
    to_fetch = [u for u in urls if u not in contents]
    fetched = await asyncio.gather(*[fetch_page(u, chars) for u in to_fetch], return_exceptions=True)
    got = dict(zip(to_fetch, fetched))
    out = []
    for u in urls:
        text = contents.get(u)
        if text is None:
            p = got.get(u)
            if isinstance(p, Exception):
                notes.append(f"{u}: {p}")
                continue
            text = p
        if text:
            out.append(_block(start + len(out), f"{prefix} {u}", text[:chars], cap=chars + 200))
    return out


def evidence_urls(evidence: str) -> set[str]:
    return set(re.findall(r"https?://[^\s)\]]+", evidence or ""))


def last_block_index(evidence: str) -> int:
    nums = [int(x) for x in re.findall(r"^\[S(\d+)\]", evidence or "", re.M)]
    return max(nums, default=0)


async def followup_evidence(queries: list[str], start: int, depth: str | None = "deep",
                            exclude: set[str] | None = None) -> str:
    """A second research pass on what the seats said they could not verify.
    Blocks are numbered from start, so citations stay unique."""
    P = profile(depth)
    deep = depth_key(depth) == "deep"
    exclude = set(exclude or ())
    notes: list[str] = []
    blocks: list[str] = []
    results = await asyncio.gather(
        *[web_search(q, P["per_engine"], P["page_chars"] if deep else 0) for q in queries], return_exceptions=True)
    page_urls: list[str] = []
    contents: dict[str, str] = {}
    for q, res in zip(queries, results):
        if isinstance(res, Exception):
            notes.append(f"follow-up search '{q}': {res}")
            continue
        fresh = [r for r in res if r.get("url") and r["url"] not in exclude]
        for row in fresh[:2]:
            if row["url"] not in page_urls and len(page_urls) < max(2, P["pages"] // 2):
                page_urls.append(row["url"])
            if row.get("content"):
                contents.setdefault(row["url"], row["content"])
        lines = "\n".join(f"- {r['title']}: {r['snippet'][:300]} ({r['url']})" + (f" [{', '.join(r.get('engines', []))}]" if r.get("engines") else "")
                          for r in fresh[:8])
        if lines:
            blocks.append(_block(start + len(blocks), f"FOLLOW-UP SEARCH for gap: {q}", lines))
    blocks += await _page_blocks(page_urls, contents, P["page_chars"], start + len(blocks), notes, "FOLLOW-UP PAGE")
    text = "\n\n".join(blocks)
    if notes:
        text += "\n\nFOLLOW-UP NOTES (things that failed):\n" + "\n".join(f"- {n}" for n in notes)
    return text[: P["pack"] // 2]


async def quick_evidence(subquestion: str, max_chars: int | None = None, depth: str | None = None) -> str:
    """The per sub question pack used by swarm workers. Every configured search
    engine is asked; the depth sets results, pages and size."""
    P = profile(depth)
    deep = depth_key(depth) == "deep"
    max_chars = max_chars or P["w_pack"]
    res = await web_search(subquestion, P["w_results"], P["w_page_chars"] if deep else 0)
    blocks = []
    for i, r in enumerate(res[: P["w_results"] * 2], 1):
        tag = f" [{', '.join(r['engines'])}]" if r.get("engines") else ""
        blocks.append(f"[S{i}] {r['title']} ({r['url']}){tag}: {r['snippet'][:300]}")
    top = [r for r in res if r.get("url")][: P["w_pages"]]
    contents = {r["url"]: r["content"] for r in top if r.get("content")}
    to_fetch = [r["url"] for r in top if r["url"] not in contents]
    pages = await asyncio.gather(*[fetch_page(u, P["w_page_chars"]) for u in to_fetch], return_exceptions=True)
    contents.update({u: p for u, p in zip(to_fetch, pages) if not isinstance(p, Exception) and p})
    for r in top:
        if contents.get(r["url"]):
            blocks.append(f"PAGE {r['url']}\n{contents[r['url']][: P['w_page_chars']]}")
    return "\n\n".join(blocks)[:max_chars]
