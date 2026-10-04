"""SEC EDGAR: filings list and annual numbers straight from what US companies
filed. No key, but SEC asks for a User-Agent with a name and an email
(set EDGAR_USER_AGENT). Non US listings (for example .TA tickers) are skipped.

Fetchers are thin; the parsers are pure functions so tests can feed fixtures.
"""
from __future__ import annotations

import httpx

from .config import env

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"

# label -> XBRL concepts to try in order (companies use different tags)
CONCEPTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Revenue", (
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
    )),
    ("Net income", ("NetIncomeLoss",)),
    ("Operating cash flow", ("NetCashProvidedByUsedInOperatingActivities",)),
    ("Long term debt", ("LongTermDebt", "LongTermDebtNoncurrent")),
)

_cik_cache: dict[str, int] = {}


class EdgarError(RuntimeError):
    pass


def _headers() -> dict:
    ua = env("EDGAR_USER_AGENT") or "SuperCouncil research tool admin@example.com"
    return {"User-Agent": ua, "Accept-Encoding": "gzip, deflate"}


async def _get_json(url: str) -> dict:
    async with httpx.AsyncClient(timeout=30, headers=_headers()) as c:
        r = await c.get(url)
    if r.status_code >= 400:
        raise EdgarError(f"SEC HTTP {r.status_code} for {url}")
    return r.json()


# ------------------------------------------------------------------ parsers

def _tickers_map(data: dict) -> dict[str, int]:
    out: dict[str, int] = {}
    for row in (data or {}).values():
        if isinstance(row, dict) and row.get("ticker") and row.get("cik_str") is not None:
            out[str(row["ticker"]).upper()] = int(row["cik_str"])
    return out


def _recent_filings(data: dict, cik: int, forms=("10-K", "10-Q", "8-K"), n: int = 8) -> list[dict]:
    recent = ((data or {}).get("filings") or {}).get("recent") or {}
    cols = ("form", "filingDate", "accessionNumber", "primaryDocument", "reportDate")
    rows = zip(*[recent.get(c) or [] for c in cols])
    out = []
    for form, fdate, acc, doc, rdate in rows:
        if form not in forms:
            continue
        out.append({
            "form": form,
            "filed": fdate,
            "period": rdate or "",
            "url": ARCHIVE_URL.format(cik=cik, acc=str(acc).replace("-", ""), doc=doc),
        })
        if len(out) >= n:
            break
    return out


def _facts_series(data: dict, concepts: tuple[str, ...], years: int = 5) -> list[tuple[int, float]]:
    """Annual (10-K, FY) values in USD for the first concept that has data,
    one value per fiscal year (latest period end wins), newest first."""
    gaap = ((data or {}).get("facts") or {}).get("us-gaap") or {}
    for concept in concepts:
        units = (gaap.get(concept) or {}).get("units") or {}
        rows = units.get("USD") or []
        by_year: dict[int, tuple[str, float]] = {}
        for r in rows:
            if r.get("form") != "10-K" or r.get("fp") != "FY" or r.get("fy") is None:
                continue
            fy, end, val = int(r["fy"]), str(r.get("end", "")), r.get("val")
            if val is None:
                continue
            if fy not in by_year or end > by_year[fy][0]:
                by_year[fy] = (end, float(val))
        if by_year:
            return [(fy, by_year[fy][1]) for fy in sorted(by_year, reverse=True)[:years]]
    return []


def facts_rows(data: dict, years: int = 5) -> list[tuple[str, int, float]]:
    out = []
    for label, concepts in CONCEPTS:
        for fy, val in _facts_series(data, concepts, years):
            out.append((label, fy, val))
    return out


# ------------------------------------------------------------------ fetchers

async def lookup_cik(ticker: str) -> int | None:
    t = ticker.strip().upper()
    if "." in t and not t.endswith((".A", ".B")):
        return None  # foreign suffix such as .TA or .L: not an SEC filer
    if not _cik_cache:
        _cik_cache.update(_tickers_map(await _get_json(TICKERS_URL)))
    return _cik_cache.get(t) or _cik_cache.get(t.replace(".", "-"))


async def recent_filings(cik: int, forms=("10-K", "10-Q", "8-K"), n: int = 8) -> tuple[str, list[dict]]:
    data = await _get_json(SUBMISSIONS_URL.format(cik=cik))
    return str(data.get("name") or ""), _recent_filings(data, cik, forms, n)


async def company_facts(cik: int, years: int = 5) -> list[tuple[str, int, float]]:
    return facts_rows(await _get_json(FACTS_URL.format(cik=cik)), years)
