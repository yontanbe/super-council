"""Offline smoke tests. No API keys and no network needed: uses the mock provider.
Run: .venv/bin/python tests/test_offline.py"""
import asyncio
import logging
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Pin every roster variable so a real .env can never send these tests to the network.
os.environ.update({
    "COUNCIL_SEATS": "mock:alpha,mock:beta,mock:gamma,mock:fail",
    "COUNCIL_CHAIR": "mock:alpha",
    "COUNCIL_SEATS_GENERAL": "", "COUNCIL_SEATS_LONGTERM": "", "COUNCIL_SEATS_PRODUCT": "",
    "COUNCIL_SEATS_STOCK": "mock:bull,mock:bear",
    "COUNCIL_CHAIR_GENERAL": "", "COUNCIL_CHAIR_STOCK": "", "COUNCIL_CHAIR_LONGTERM": "", "COUNCIL_CHAIR_PRODUCT": "",
    "COUNCIL_SWARM_SEATS": "mock:w1,mock:w2",
    "COUNCIL_REVIEW_SEATS": "mock:critic",
    "COUNCIL_CROSS_EXAM": "", "COUNCIL_MAX_OUTPUT_CHARS": "60000",
    "COUNCIL_SEARCH_PROVIDERS": "ddg",
    "TAVILY_API_KEY": "", "EXA_API_KEY": "", "COMPOSIO_API_KEY": "", "PERPLEXITY_API_KEY": "",
    "OLLAMA_BASE_URL": "", "COUNCIL_LATEST": "off",
})

from council import config, edgar, engine, runs, scrapers  # noqa: E402
from council.config import DEFAULT_SEATS, parse_seats, resolve_roster  # noqa: E402
from council.providers import compat_info, credential_problem, redact  # noqa: E402

config.RUNS_DIR = Path(tempfile.mkdtemp(prefix="council-runs-"))
config.CHATS_DIR = Path(tempfile.mkdtemp(prefix="council-chats-"))
from council import live_models  # noqa: E402

live_models.CACHE_PATH = Path(tempfile.mkdtemp(prefix="council-cache-")) / "models.json"
logging.disable(logging.INFO)  # keep test output to ok lines


# ------------------------------------------------------------------ config and providers

def test_parse_seats():
    s = parse_seats("openrouter:deepseek/deepseek-r1:free, openai:gpt-5\nhf:Qwen/Qwen3")
    assert [x.provider for x in s] == ["openrouter", "openai", "hf"]
    assert s[0].model == "deepseek/deepseek-r1:free"


def test_default_openrouter_pack():
    s = parse_seats(DEFAULT_SEATS)
    assert s[0].id == "claude_cli:sonnet"
    ors = [x for x in s if x.provider == "openrouter"]
    assert len(ors) == 5
    assert [x.model for x in ors] == ["@openai", "@kimi", "@glm", "@deepseek", "@nemotron"]
    families = {live_models.resolve_seat(x).model.split("/")[0] for x in ors}  # offline: the fallback ids
    assert families == {"openai", "moonshotai", "z-ai", "deepseek", "nvidia"}, families


def test_resolve_roster():
    st = resolve_roster("stock")
    assert [x.id for x in st.seats] == ["mock:bull", "mock:bear"]
    assert st.sources["seats"] == "COUNCIL_SEATS_STOCK"
    pr = resolve_roster("product")
    assert pr.sources["seats"] == "COUNCIL_SEATS" and len(pr.seats) == 4
    assert [x.id for x in pr.swarm_seats] == ["mock:w1", "mock:w2"]
    assert [x.id for x in pr.review_seats] == ["mock:critic"]
    assert pr.chair and pr.chair.id == "mock:alpha"
    os.environ["COUNCIL_SWARM_SEATS"] = ""
    try:
        assert resolve_roster("general").swarm_seats == resolve_roster("general").seats
    finally:
        os.environ["COUNCIL_SWARM_SEATS"] = "mock:w1,mock:w2"


def test_domain_keys_match_roles():
    from council.roles import DOMAINS

    assert set(config.DOMAIN_KEYS) == set(DOMAINS)


def test_credential_problem_new_providers():
    assert credential_problem("ollama") is None
    assert credential_problem("perplexity") == "PERPLEXITY_API_KEY missing"
    assert credential_problem("nope") == "unknown provider nope"
    os.environ["OLLAMA_BASE_URL"] = "http://10.0.0.5:11434/v1"
    try:
        assert compat_info("ollama")[0] == "http://10.0.0.5:11434/v1"
    finally:
        os.environ["OLLAMA_BASE_URL"] = ""


def test_redact():
    os.environ["OPENAI_API_KEY"] = "sk-test1234567890abcdef"
    try:
        out = redact("failed with key sk-test1234567890abcdef and Bearer abcdefghijklmnop")
        assert "sk-test" not in out and "abcdefghijklmnop" not in out
    finally:
        os.environ.pop("OPENAI_API_KEY")


def test_url_guard():
    assert scrapers.is_public_http("https://example.com/a")
    assert not scrapers.is_public_http("http://localhost:8000")
    assert not scrapers.is_public_http("http://192.168.1.5/x")
    assert not scrapers.is_public_http("file:///etc/passwd")


def test_parse_list():
    assert engine._parse_list('noise ["a long question one", "a long question two"] tail', 5) == [
        "a long question one", "a long question two"]
    assert len(engine._parse_list("1. first question here\n2. second question here", 5)) == 2


def test_domain_alias():
    assert engine.domain_key("Invest") == "longterm"
    assert engine.domain_key("unknown") == "general"


# ------------------------------------------------------------------ scraper parsers

RSS = """<?xml version="1.0"?><rss><channel>
<item><title>Nvidia beats estimates</title><link>https://news.google.com/a</link>
<pubDate>Mon, 01 Sep 2026 10:00:00 GMT</pubDate><source url="https://r.com">Reuters</source></item>
<item><title>Chip stocks slide</title><link>https://news.google.com/b</link>
<pubDate>Tue, 02 Sep 2026 10:00:00 GMT</pubDate><source url="https://b.com">Bloomberg</source></item>
</channel></rss>"""


def test_parse_rss():
    rows = scrapers._parse_rss(RSS, 5)
    assert len(rows) == 2 and rows[0]["title"] == "Nvidia beats estimates"
    assert "Reuters" in rows[0]["snippet"]
    assert len(scrapers._parse_rss(RSS, 1)) == 1


def test_exa_rows():
    rows = scrapers._exa_rows({"results": [
        {"title": "T", "url": "https://x.com", "publishedDate": "2026-09-01T00:00:00Z", "highlights": ["a", "b"]},
        {"url": "https://y.com", "text": "body text"},
    ]})
    assert rows[0]["snippet"].startswith("2026-09-01") and "a ... b" in rows[0]["snippet"]
    assert rows[1]["snippet"] == "body text"


def test_edgar_parsers():
    sub = {"name": "Acme", "filings": {"recent": {
        "form": ["4", "10-K", "8-K", "10-Q"],
        "filingDate": ["2026-09-01", "2026-02-01", "2026-01-15", "2025-11-01"],
        "accessionNumber": ["0000-1", "0000320193-26-000010", "0000-3", "0000-4"],
        "primaryDocument": ["f4.xml", "a10k.htm", "e8k.htm", "q.htm"],
        "reportDate": ["", "2025-12-31", "", "2025-09-30"],
    }}}
    rows = edgar._recent_filings(sub, 320193)
    assert [r["form"] for r in rows] == ["10-K", "8-K", "10-Q"]
    assert rows[0]["url"] == "https://www.sec.gov/Archives/edgar/data/320193/000032019326000010/a10k.htm"
    facts = {"facts": {"us-gaap": {
        "Revenues": {"units": {"USD": [
            {"form": "10-K", "fp": "FY", "fy": 2025, "end": "2024-12-31", "val": 90},
            {"form": "10-K", "fp": "FY", "fy": 2025, "end": "2025-12-31", "val": 100},
            {"form": "10-Q", "fp": "Q1", "fy": 2025, "end": "2025-03-31", "val": 20},
            {"form": "10-K", "fp": "FY", "fy": 2024, "end": "2024-12-31", "val": 90},
        ]}},
        "NetIncomeLoss": {"units": {"USD": [{"form": "10-K", "fp": "FY", "fy": 2025, "end": "2025-12-31", "val": 10}]}},
    }}}
    out = edgar.facts_rows(facts)
    assert ("Revenue", 2025, 100.0) in out and ("Revenue", 2024, 90.0) in out
    assert ("Net income", 2025, 10.0) in out
    assert edgar._tickers_map({"0": {"ticker": "aapl", "cik_str": 320193}}) == {"AAPL": 320193}


def test_composio_rows():
    exa = {"data": {"results": [{"title": "E", "url": "https://e.com", "highlights": ["h1"]}]}}
    tav = {"results": [{"title": "T", "url": "https://t.com", "content": "c"}]}
    comp = {"results": {"citations": [{"title": "C", "link": "https://c.com", "snippet": "s"}]}}
    assert scrapers._composio_rows(exa)[0]["snippet"] == "h1"
    assert scrapers._composio_rows(tav)[0]["snippet"] == "c"
    assert scrapers._composio_rows(comp)[0]["url"] == "https://c.com"


async def test_composio_allowlist():
    os.environ["COMPOSIO_API_KEY"] = "x" * 12
    try:
        await scrapers.composio_execute("GMAIL_SEND_EMAIL", {"to": "a@b.c"})
        raise AssertionError("allowlist should refuse")
    except scrapers.ScrapeError as e:
        assert "COMPOSIO_ALLOWED_TOOLS" in str(e)
    finally:
        os.environ["COMPOSIO_API_KEY"] = ""


async def test_scrapers_fail_soft_offline():
    import httpx

    class Dead:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, *a, **k):
            raise httpx.ConnectError("offline")

        post = get

    async def no_stock(t):
        raise scrapers.ScrapeError("offline")

    saved = (scrapers.httpx.AsyncClient, edgar.httpx.AsyncClient, scrapers.stock_snapshot)
    scrapers.httpx.AsyncClient = Dead
    edgar.httpx.AsyncClient = Dead
    scrapers.stock_snapshot = no_stock
    os.environ.update({"EXA_API_KEY": "x" * 12, "COMPOSIO_API_KEY": "x" * 12, "COUNCIL_SEARCH_PROVIDERS": "exa,composio"})
    try:
        pack = await scrapers.build_evidence("stock", "is it cheap", ["AAPL"])
        assert "SCRAPER NOTES" in pack and "EDGAR" in pack and "search" in pack
    finally:
        scrapers.httpx.AsyncClient, edgar.httpx.AsyncClient, scrapers.stock_snapshot = saved
        os.environ.update({"EXA_API_KEY": "", "COMPOSIO_API_KEY": "", "COUNCIL_SEARCH_PROVIDERS": "ddg"})


# ------------------------------------------------------------------ engine

def test_confidence():
    assert engine._confidence("blah\nCONFIDENCE: 7/10") == 7
    assert engine._confidence("CONFIDENCE: 3/10 then CONFIDENCE: 12 / 10") == 10
    assert engine._confidence("nothing here") is None


def test_unverified_numbers():
    t = engine.Turn(config.Seat("mock", "beta"), "Analyst", 2, "revenue grew 23% to $4.2B in 2024", True, 1.0)
    out = engine._unverified_numbers([t], "Revenue was 4.2B last year")
    assert any(x.startswith("23%") for x in out), out
    assert not any("4.2" in x for x in out) and not any("2024" in x for x in out)


def test_dedupe():
    items = ["second sub question about risks", "second sub question about the risks", "first one on the topic"]
    assert engine._dedupe(items) == ["second sub question about risks", "first one on the topic"]


async def test_debate():
    out = await engine.debate("Is this idea any good?", "product", rounds=2)
    assert "## Round 2" in out and "Chair synthesis" in out
    assert "mock failure" in out  # the failing seat is reported, not fatal
    assert "mock/alpha" in out
    assert "## Confidence votes" in out and "->" in out


async def test_stock_roster_used():
    out = await engine.debate("Is ACME cheap?", "stock", rounds=1)
    assert "mock/bull" in out and "mock/gamma" not in out
    assert "COUNCIL_SEATS_STOCK" in out


async def test_cross_exam():
    out = await engine.debate("Is this idea any good?", "product", rounds=2, cross_exam=True)
    assert "## Cross examination" in out
    assert "asks mock/beta" in out and "replies to mock/alpha" in out
    assert "QUESTION TO" not in out.split("## Cross examination")[1].split("## Round 2")[0]


async def test_debate_evidence_claim_check():
    out = await engine.debate("Growth?", "general", rounds=1, evidence="[S1] revenue 4.2B")
    assert "Evidence pack" in out


async def test_swarm():
    out = await engine.swarm("Long term outlook?", "longterm", workers=4, research=False, review=True)
    assert "## Worker reports" in out and "## Review notes" in out and "Chair synthesis" in out
    assert "By mock/w1" in out and "mock/critic" in out
    assert "the risks" not in out.split("## Worker reports")[1].split("## Review notes")[0]  # deduped


async def test_swarm_planner_fallback():
    os.environ["COUNCIL_CHAIR"] = "mock:fail"
    try:
        out = await engine.swarm("Anything?", "general", workers=3, research=False)
        assert "## Worker reports" in out
    finally:
        os.environ["COUNCIL_CHAIR"] = "mock:alpha"


async def test_deep():
    out = await engine.deep("Big question?", "general", workers=3, rounds=2, research=False, cross_exam=True)
    assert "## Swarm phase" in out and "## Debate phase" in out and "## Round 1" in out
    assert "Chair synthesis" in out and "## Cross examination" in out


async def test_output_budget():
    os.environ["COUNCIL_MAX_OUTPUT_CHARS"] = "500"
    try:
        out = await engine.debate("Short?", "general", rounds=2)
        assert "Full transcript saved" in out and "(short)" in out
    finally:
        os.environ["COUNCIL_MAX_OUTPUT_CHARS"] = "60000"


async def test_doctor():
    out = await engine.doctor("general")
    assert "- ok mock:alpha" in out and "- FAIL mock:fail" in out


async def test_runs_tool():
    await engine.debate("Run file test question?", "general", rounds=1)
    rows = runs.list_runs(50)
    assert any(r.get("mode") == "debate" and "Run file test" in r.get("question", "") for r in rows)
    name = next(r["name"] for r in rows if "Run file test" in r.get("question", ""))
    assert "mock answer" in runs.read_run(name, "Chair synthesis")
    for bad in ("../../etc/passwd", "../x.md"):
        try:
            runs.read_run(bad)
            raise AssertionError("traversal should fail")
        except (ValueError, FileNotFoundError):
            pass


# ------------------------------------------------------------------ server

async def test_server_tools():
    from council import server

    names = {t.name for t in await server.mcp.list_tools()}
    expected = {"council_status", "council_debate", "council_swarm", "council_research",
                "web_search", "fetch_page", "stock_snapshot", "community_search",
                "apify_run", "list_provider_models", "council_doctor", "council_deep",
                "council_runs", "sec_filings", "google_news", "composio_run", "council_template", "list_templates"}
    assert expected <= names, expected - names
    await server.mcp.call_tool("council_status", {})


async def test_status_shows_domains():
    from council import server

    out = await server.council_status()
    assert "Roster for stock" in out and "COUNCIL_SEATS_STOCK" in out
    assert "mock:critic" in out and "search engines" in out and "research depth" in out


def test_nested_guard():
    from council import server

    os.environ["COUNCIL_NESTED"] = "1"
    try:
        server._guard()
        raise AssertionError("guard should raise")
    except RuntimeError:
        pass
    finally:
        os.environ.pop("COUNCIL_NESTED")


# ------------------------------------------------------------------ web ui

def _client():
    from starlette.testclient import TestClient
    from council import web

    return TestClient(web.app, base_url="http://127.0.0.1:8765")


def test_web_guard():
    with _client() as c:
        assert c.get("/api/status").status_code == 200
        assert c.post("/api/run", json={"mode": "doctor"}).status_code == 403  # no X-Council header
        assert c.get("/api/status", headers={"Host": "evil.example"}).status_code == 403
        assert c.get("/api/status", headers={"Origin": "https://evil.example"}).status_code == 403
        assert c.get("/").status_code == 200 and "app.js" in c.get("/console").text


def test_web_debate_job():
    import time

    with _client() as c:
        st = c.get("/api/status").json()
        assert set(st["rosters"]) == set(config.DOMAIN_KEYS)
        assert st["rosters"]["stock"]["seats"][0]["seat"] == "mock:bull"
        r = c.post("/api/run", headers={"X-Council": "1"},
                   json={"mode": "debate", "question": "Web test?", "research": False, "rounds": 2, "cross_exam": True})
        jid = r.json()["id"]
        for _ in range(200):
            snap = c.get(f"/api/run/{jid}").json()
            if snap["status"] != "running":
                break
            time.sleep(0.05)
        assert snap["status"] == "done", snap["status"]
        kinds = {e["type"] for e in snap["events_list"]}
        assert {"roster", "phase", "turn", "evidence", "result"} <= kinds, kinds
        res = snap["result"]
        assert res["mode"] == "debate" and len(res["rounds"]) == 2 and res["cross"]
        assert res["saved"] and c.get(f"/api/runs/{res['saved']}").json()["sections"]
        body = c.get(f"/api/run/{jid}/events").text
        assert "data: " in body and "event: end" in body


def test_web_swarm_and_doctor_jobs():
    import time

    with _client() as c:
        ids = [c.post("/api/run", headers={"X-Council": "1"}, json=j).json()["id"] for j in (
            {"mode": "swarm", "question": "Swarm web?", "research": False, "workers": 3, "review": True},
            {"mode": "doctor"},
        )]
        for jid in ids:
            for _ in range(200):
                snap = c.get(f"/api/run/{jid}").json()
                if snap["status"] != "running":
                    break
                time.sleep(0.05)
            assert snap["status"] == "done", snap
        assert c.get(f"/api/run/{ids[0]}").json()["result"]["reports"]
        assert any(r["status"] == "FAIL" for r in c.get(f"/api/run/{ids[1]}").json()["result"]["seats"])


def test_web_settings_never_leak_secrets():
    from council import web

    tmp = Path(tempfile.mkdtemp()) / ".env"
    tmp.write_text("# my comment\nCOUNCIL_CROSS_EXAM=0\nOPENAI_API_KEY=\n", encoding="utf-8")
    old_path, web.ENV_PATH = web.ENV_PATH, tmp
    try:
        with _client() as c:
            h = {"X-Council": "1"}
            r = c.post("/api/settings", headers=h, json={"settings": {"COUNCIL_CROSS_EXAM": "1"},
                                                         "secrets": {"OPENAI_API_KEY": "sk-webtest1234567890"}})
            assert r.status_code == 200
            text = tmp.read_text()
            assert "# my comment" in text and "COUNCIL_CROSS_EXAM=1" in text and "sk-webtest1234567890" in text
            got = c.get("/api/settings").text
            assert "sk-webtest" not in got and '"OPENAI_API_KEY":true' in got.replace(" ", "")
            assert c.post("/api/settings", headers=h, json={"settings": {"PATH": "/x"}}).status_code == 400
    finally:
        web.ENV_PATH = old_path
        os.environ.pop("OPENAI_API_KEY", None)
        os.environ["COUNCIL_CROSS_EXAM"] = ""


# ------------------------------------------------------------------ claude code agents and commands

async def test_agents_and_commands():
    import re as _re

    from council import server

    root = Path(__file__).resolve().parent.parent / ".claude"
    tools = {f"mcp__super-council__{t.name}" for t in await server.mcp.list_tools()}
    builtin = {"Read", "Grep", "Glob", "Bash", "Edit", "Write", "WebSearch", "WebFetch"}
    names = set()
    for f in sorted((root / "agents").glob("*.md")):
        text = f.read_text(encoding="utf-8")
        assert text.startswith("---\n"), f.name
        head = text.split("\n---", 2)[0]
        meta = dict(line.split(":", 1) for line in head.splitlines()[1:] if ":" in line)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        assert meta["name"] == f.stem, f.name
        assert len(meta["description"]) > 40, f.name
        for tool in [x.strip() for x in meta["tools"].split(",")]:
            assert tool in tools or tool in builtin, (f.name, tool)
        assert "apify_run" not in meta["tools"] and "composio_run" not in meta["tools"], f.name
        names.add(f.stem)
    assert {"council-fact-checker", "council-red-team", "council-swarm-researcher"} <= names
    for cmd in ("panel.md", "verify.md"):
        body = (root / "commands" / cmd).read_text(encoding="utf-8")
        for ref in set(_re.findall(r"council-[a-z-]+", body)):
            assert ref in names, (cmd, ref)


# ------------------------------------------------------------------ templates

def test_templates_build():
    from council import templates

    assert set(templates.TEMPLATES) == {"idea", "position", "personal", "viral", "aijob"}
    idea = templates.get("idea")
    q = idea.question({"kind": "Web3 / crypto", "idea": "NFT concert tickets"})
    assert q.startswith("Evaluate this Web3 / crypto idea: NFT concert tickets")
    assert "Token necessity test" in q and "App Store" not in q
    assert idea.missing({"kind": "Mobile app"}) == ["The idea"]
    pos = templates.get("position")
    assert pos.tickers({"ticker": " nvda$ "}) == ["NVDA"]
    assert "add, hold, trim, exit" in pos.question({"ticker": "NVDA"})
    assert "buy, sell or hold" in pos.domain.guardrail
    assert templates.get("finance") is templates.get("personal")  # command alias
    for t in templates.TEMPLATES.values():
        assert t.roster_domain in config.DOMAIN_KEYS and t.evidence_domain in config.DOMAIN_KEYS
        assert len(t.domain.roles) >= 5 and len(t.domain.verdict_sections) >= 5
        assert any(f.required for f in t.fields)


def test_personal_template_keeps_details_out_of_search():
    from council import templates

    t = templates.get("personal")
    inputs = {"country": "Israel", "income": "18,537 ILS", "debts": "car loan 45,000", "goals": "apartment in 4 years"}
    q = t.search_query(inputs)
    assert "18,537" not in q and "45,000" not in q and "apartment" not in q and "Israel" in q
    assert t.research_default is False and templates.worker_research(t, True) is False
    assert "18,537 ILS" in t.question(inputs)  # the seats still see the details


async def test_template_debate_uses_template_roles():
    from council import templates

    async def offline(t):
        raise scrapers.ScrapeError("offline test")

    saved = (scrapers.stock_snapshot, scrapers.edgar_snapshot)
    scrapers.stock_snapshot = scrapers.edgar_snapshot = offline
    try:
        out = await templates.run(templates.get("position"), {"ticker": "ACME", "avg_cost": "10"}, rounds=1,
                                  research=False, cross_exam=False, detail="full")
    finally:
        scrapers.stock_snapshot, scrapers.edgar_snapshot = saved
    assert "Stock position review" in out and "Thesis auditor" in out
    assert "mock/bull" in out  # position sits on the stock roster
    rows = runs.list_runs(100)
    assert any(r.get("domain") == "position" and r.get("question") == "Review my position in ACME" for r in rows)
    try:
        await templates.run(templates.get("idea"), {"kind": "Mobile app"})
        raise AssertionError("missing field should raise")
    except ValueError as e:
        assert "The idea" in str(e)


def test_web_template_job():
    import time

    with _client() as c:
        tl = c.get("/api/templates").json()
        assert [t["key"] for t in tl] == ["idea", "position", "personal", "viral", "aijob"]
        h = {"X-Council": "1"}
        pv = c.post("/api/templates/viral/preview", headers=h, json={"inputs": {"claim": "Sharks on the highway"}}).json()
        assert pv["question"].startswith("Fact check this claim") and pv["missing"] == []
        assert c.post("/api/run", headers=h, json={"mode": "debate", "template": "idea", "inputs": {}}).status_code == 400
        r = c.post("/api/run", headers=h, json={"mode": "swarm", "template": "personal", "workers": 2, "review": False,
                                                 "inputs": {"goals": "retire at 60", "income": "20,000"}})
        jid = r.json()["id"]
        for _ in range(200):
            snap = c.get(f"/api/run/{jid}").json()
            if snap["status"] != "running":
                break
            time.sleep(0.05)
        assert snap["status"] == "done", snap
        assert snap["params"]["template"] == "personal" and snap["params"]["title"].startswith("Review my financial")
        roster_ev = next(e for e in snap["events_list"] if e["type"] == "roster")
        assert roster_ev["domain"] == "personal" and roster_ev["roster_domain"] == "longterm"


# ------------------------------------------------------------------ deep research

class _env:
    """Set env vars for one test and restore them after."""

    def __init__(self, **kv):
        self.kv, self.old = kv, {}

    def __enter__(self):
        for k, v in self.kv.items():
            self.old[k] = os.environ.get(k)
            os.environ[k] = v

    def __exit__(self, *a):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def test_merge_results():
    a = [{"title": "A", "url": "https://www.site.com/x/?utm_source=t", "snippet": "short"},
         {"title": "B", "url": "https://b.com/1", "snippet": "b"}]
    b = [{"title": "A2", "url": "http://site.com/x", "snippet": "a much longer snippet", "content": "full text " * 60},
         {"title": "C", "url": "https://c.com/", "snippet": "c"}]
    rows = scrapers._merge_results([("exa", a), ("ddg", b)], 10)
    assert len(rows) == 3, rows
    assert rows[0]["engines"] == ["exa", "ddg"] and rows[0]["snippet"] == "a much longer snippet" and rows[0]["content"]
    assert [r["title"] for r in rows[1:]] == ["B", "C"]  # round robin by rank after the agreed page
    assert len(scrapers._merge_results([("exa", a), ("ddg", b)], 2)) == 2
    assert scrapers._norm_url("https://WWW.x.com/a/?gclid=1&id=3#top") == "x.com/a?id=3"


async def test_search_fanout_and_first_mode():
    calls = []

    async def good(q, n):
        calls.append("good")
        return [{"title": "g", "url": "https://g.com", "snippet": "s"}]

    async def bad(q, n):
        calls.append("bad")
        raise RuntimeError("boom")

    async def other(q, n):
        calls.append("other")
        return [{"title": "o", "url": "https://o.com", "snippet": "s"}]

    saved = dict(scrapers._SEARCHERS)
    scrapers._SEARCHERS.update({"tavily": (bad, lambda: True), "exa": (good, lambda: True), "ddg": (other, lambda: True)})
    try:
        with _env(COUNCIL_SEARCH_PROVIDERS="tavily,exa,ddg", COUNCIL_SEARCH_MODE="all"):
            rows = await scrapers.web_search("q", 5)
            assert {r["url"] for r in rows} == {"https://g.com", "https://o.com"}
            assert sorted(calls) == ["bad", "good", "other"]
        calls.clear()
        with _env(COUNCIL_SEARCH_PROVIDERS="tavily,exa,ddg", COUNCIL_SEARCH_MODE="first"):
            rows = await scrapers.web_search("q", 5)
            assert [r["url"] for r in rows] == ["https://g.com"] and rows[0]["engines"] == ["exa"]
            assert calls == ["bad", "good"]
    finally:
        scrapers._SEARCHERS.clear()
        scrapers._SEARCHERS.update(saved)


async def test_research_depth():
    import re as _re

    with _env(COUNCIL_MOCK_SEARCH="1", COUNCIL_SEARCH_PROVIDERS="mockweb,mockexa", COUNCIL_NEWS="0"):
        counts = {}
        for d in ("quick", "standard", "deep"):
            pack = await scrapers.build_evidence("general", "is coffee healthy", depth=d)
            counts[d] = (len(_re.findall(r"^\[S\d+\] SEARCH", pack, _re.M)), len(_re.findall(r"^\[S\d+\] PAGE", pack, _re.M)))
            assert len(pack) <= scrapers.profile(d)["pack"] + 30
            assert "[mockexa, mockweb]" in pack or "[mockweb, mockexa]" in pack
        assert counts["quick"][0] == 1 and counts["standard"][0] == 4 and counts["deep"][0] == 8, counts
        assert counts["quick"][1] < counts["standard"][1] < counts["deep"][1], counts
        w = await scrapers.quick_evidence("is tea healthy", depth="deep")
        assert w.count("PAGE https://") == scrapers.profile("deep")["w_pages"]
    assert scrapers.depth_key("nonsense") == "standard" and scrapers.depth_key("DEEP") == "deep"


def test_gap_queries():
    mk = lambda txt: engine.Turn(config.Seat("mock", "x"), "Analyst", 1, txt, True, 1.0)
    turns = [mk("answer\nGAPS: no segment revenue data for the cloud unit; none\nCONFIDENCE: 6/10"),
             mk("GAPS: could not verify segment revenue data for cloud unit"),
             mk("GAPS: customer churn figures. pricing of the main competitor"),
             engine.Turn(config.Seat("mock", "y"), "Skeptic", 1, "GAPS: ignored because failed", False, 1.0)]
    qs = engine._gap_queries(turns, "Is ACME cloud business durable?")
    assert any("segment revenue data" in q for q in qs) and len([q for q in qs if "segment revenue" in q]) == 1, qs
    assert any("customer churn figures" in q for q in qs) and any("main competitor" in q for q in qs), qs
    assert all(q.startswith("Is ACME cloud") or "cloud" in q for q in qs), qs
    assert not any("ignored" in q for q in qs) and len(qs) <= 4


async def test_followup_research_pass():
    events = []

    async def log(m):
        pass

    async def ev(e):
        events.append(e)

    log.event = ev
    with _env(COUNCIL_MOCK_SEARCH="1", COUNCIL_SEARCH_PROVIDERS="mockweb,mockexa", COUNCIL_NEWS="0"):
        evidence = await scrapers.build_evidence("general", "is coffee healthy", depth="quick")
        last = scrapers.last_block_index(evidence)
        res = await engine.debate_run("Is coffee healthy?", "general", 2, evidence, True, log, False,
                                      depth="deep", followup=True)
    kinds = [e["type"] for e in events]
    assert {"type": "phase", "name": "research2"}.items() <= next(e for e in events if e.get("name") == "research2").items()
    add = next(e for e in events if e["type"] == "evidence_add")
    assert f"[S{last + 1}] FOLLOW-UP SEARCH for gap:" in add["text"], add["text"][:200]
    assert kinds.index("evidence_add") < max(i for i, e in enumerate(events) if e["type"] == "turn" and e["turn"]["round"] == 2)
    text = res.saved.read_text()
    assert "FOLLOW-UP SEARCH" in text and "GAPS:" in text
    roster = next(e for e in events if e["type"] == "roster")
    assert roster["depth"] == "deep" and roster["followup"] is True


async def test_personal_template_never_runs_followup():
    from council import templates

    with _env(COUNCIL_MOCK_SEARCH="1", COUNCIL_SEARCH_PROVIDERS="mockweb,mockexa", COUNCIL_NEWS="0"):
        out = await templates.run(templates.get("personal"), {"goals": "retire at 60", "income": "31,337 ILS"},
                                  rounds=2, research=True, cross_exam=False, detail="full", depth="deep")
    assert "FOLLOW-UP" not in out
    name = next(r["name"] for r in runs.list_runs(100) if r.get("domain") == "personal")
    assert "FOLLOW-UP" not in runs.read_run(name, "", 10**7)


# ------------------------------------------------------------------ chat page

def test_think_filter_across_chunks():
    from council.providers import _ThinkFilter

    f = _ThinkFilter()
    out = "".join(f.feed(c) for c in ["Hel", "lo <thi", "nk>hidden", " more</th", "ink> world", " a <", "b> c"]) + f.flush()
    assert out == "Hello  world a <b> c", out


async def test_stream_mock_and_cli_parser():
    from council.providers import _cli_text, _flat_prompt, stream

    chunks = [c async for c in stream(config.Seat("mock", "alpha"), "", [{"role": "user", "content": "Is tea healthy?"}])]
    assert len(chunks) > 3 and "".join(chunks) == "[mock/alpha] mock reply to: Is tea healthy?"
    ev = {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hi"}}}
    assert _cli_text(ev) == ("Hi", "") and _cli_text({"type": "result", "result": "Hi"}) == ("", "Hi")
    flat = _flat_prompt("SYS", [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"},
                                {"role": "user", "content": "c"}])
    assert flat.startswith("SYS") and "Assistant: b" in flat and flat.endswith("User: c")


async def test_debate_with_chosen_seats():
    res = await engine.debate_run("Pick?", "general", 1, "", True, None, False, save=False,
                                  seats=[config.Seat("mock", "x1"), config.Seat("mock", "x2")])
    labels = {t.seat.label for t in res.rounds[0]}
    assert labels == {"mock/x1", "mock/x2"}, labels  # COUNCIL_SEATS (alpha, beta...) is ignored


def test_catalog_names_and_groups():
    from council import catalog

    name = lambda sid: catalog.display_name(parse_seats(sid)[0])
    assert name("openrouter:openai/gpt-5.5") == "GPT-5.5" and name("openrouter:z-ai/glm-5.1") == "GLM-5.1"
    assert name("claude_cli:sonnet") == "Claude Sonnet" and name("openrouter:moonshotai/kimi-k2.6") == "Kimi K2.6"
    assert name("openrouter:deepseek/deepseek-v4-pro") == "DeepSeek V4 Pro"
    c = catalog.catalog()
    fams = [g["family"] for g in c["groups"]]
    assert fams.index("claude") < fams.index("openai") < fams.index("kimi")
    assert any(m["id"] == "mock:alpha" for m in c["models"])
    keys = [p["key"] for p in c["presets"]]
    assert "council" in keys and keys[0] == "mine", keys  # mock seats are ready, so the mixed preset leads
    assert name("codex_cli:default") == "ChatGPT (Codex)" and name("cursor_cli:auto") == "Cursor Auto"
    fam = lambda sid: catalog.family(parse_seats(sid)[0])
    assert fam("codex_cli:gpt-5.5") == "openai" and fam("gemini_cli:default") == "google"
    assert fam("cursor_cli:auto") == "cursor" and fam("cursor_cli:claude-4.5-sonnet") == "claude"
    assert fam("moonshot:kimi-k2.6") == "kimi" and fam("zai:glm-5.1") == "glm"
    assert [catalog.via(p) for p in ("codex_cli", "openrouter", "deepseek", "ollama")] == [
        "subscription", "aggregator", "api", "local"]
    # Mixed preset: subscriptions first, one seat per family, logged out seats excluded.
    models = [catalog.entry(parse_seats(s)[0], "curated") for s in
              ("openrouter:openai/gpt-5.5", "codex_cli:default", "openrouter:z-ai/glm-5.1", "zai:glm-5.1")]
    for m in models:
        m["ready"] = True
    assert catalog.mixed(models) == ["codex_cli:default", "zai:glm-5.1"]
    out = catalog.catalog(signed_out={"claude_cli"})
    assert all(not m["ready"] and "signed in" in m["reason"] for m in out["models"] if m["provider"] == "claude_cli")


def test_chats_store_and_history():
    from council import chats

    conv = chats.new(["mock:a"])
    chats.add_message(conv["id"], {"role": "user", "content": "First question here\nmore"})
    chats.add_message(conv["id"], {"role": "assistant", "kind": "council", "content": "Verdict text"})
    chats.add_message(conv["id"], {"role": "assistant", "kind": "chat", "content": "", "status": "running"})
    c = chats.load(conv["id"])
    assert c["title"] == "First question here"
    h = chats.history(c)
    assert [t["role"] for t in h] == ["user", "assistant"] and h[1]["content"].startswith("(Council verdict)")
    assert "EARLIER IN THIS CONVERSATION" in chats.context_block(c)
    for bad in ("../x", "ABC", "12345678901z"):
        try:
            chats.load(bad)
            raise AssertionError("bad id accepted")
        except ValueError:
            pass
    assert chats.delete(conv["id"]) and not chats.delete(conv["id"])


def _wait(c, jid):
    import time

    for _ in range(400):
        snap = c.get(f"/api/run/{jid}").json()
        if snap["status"] != "running":
            return snap
        time.sleep(0.03)
    raise AssertionError("job did not finish")


def test_web_chat_and_council_in_conversation():
    h = {"X-Council": "1"}
    with _env(COUNCIL_MOCK_SEARCH="1", COUNCIL_SEARCH_PROVIDERS="mockweb", COUNCIL_NEWS="0"), _client() as c:
        assert "app.js" in c.get("/console").text and c.get("/").status_code == 200
        r = c.post("/api/run", headers=h, json={"mode": "chat", "seat": "mock:alpha", "message": "Is tea healthy?",
                                                 "search": "quick"})
        snap = _wait(c, r.json()["id"])
        kinds = [e["type"] for e in snap["events_list"]]
        assert snap["status"] == "done" and "evidence" in kinds and "chat_start" in kinds and "delta" in kinds
        text = "".join(e["text"] for e in snap["events_list"] if e["type"] == "delta")
        assert text == snap["result"]["text"]
        cid = snap["params"]["conversation_id"]
        r2 = c.post("/api/run", headers=h, json={"mode": "debate", "seats": ["mock:beta", "mock:gamma"],
                                                  "conversation_id": cid, "message": "And coffee?", "rounds": 1,
                                                  "research": False, "cross_exam": False})
        snap2 = _wait(c, r2.json()["id"])
        assert snap2["status"] == "done", snap2
        assert snap2["params"]["question"].startswith("And coffee?") and "EARLIER IN THIS CONVERSATION" in snap2["params"]["question"]
        roster = next(e for e in snap2["events_list"] if e["type"] == "roster")
        assert {s["seat"] for s in roster["seats"]} == {"mock:beta", "mock:gamma"}
        conv = c.get(f"/api/conversations/{cid}").json()
        assert [(m["role"], m.get("kind"), m.get("status")) for m in conv["messages"]] == [
            ("user", None, None), ("assistant", "chat", "done"), ("user", None, None), ("assistant", "council", "done")]
        assert conv["messages"][1]["content"] == text and conv["messages"][1]["sources"]
        assert conv["messages"][3]["content"] and conv["messages"][3]["job_id"] == r2.json()["id"]
        assert c.patch(f"/api/conversations/{cid}", headers=h, json={"title": "Tea"}).json()["title"] == "Tea"
        assert any(x["id"] == cid for x in c.get("/api/conversations").json())
        assert c.post("/api/run", headers=h, json={"mode": "debate", "seats": ["evil:x"], "message": "q"}).status_code == 400
        assert c.post("/api/run", headers=h, json={"mode": "chat", "seat": "mock:a", "message": "q",
                                                   "conversation_id": "ffffffffffff"}).status_code == 404
        assert c.delete(f"/api/conversations/{cid}").status_code == 403  # no X-Council header
        assert c.delete(f"/api/conversations/{cid}", headers=h).json()["ok"] is True
        assert c.get("/api/catalog").json()["groups"]


FAKE_CLI = r"""#!PYTHON
import json, os, sys, time
name = os.path.basename(sys.argv[0]); args = sys.argv[1:]
log = os.environ["FAKE_LOG"]
def out(o): print(json.dumps(o), flush=True)
def record(stdin=""):
    with open(log, "a") as f:
        f.write(json.dumps({"name": name, "args": args, "stdin": stdin, "cwd": os.getcwd(),
                            "keys": sorted(k for k in os.environ if k.endswith("_API_KEY")),
                            "nested": os.environ.get("COUNCIL_NESTED")}) + "\n")
mode = os.environ.get("FAKE_MODE", "ok")
if name == "codex":
    if args[:2] == ["login", "status"]:
        print("Logged in using ChatGPT"); sys.exit(0)
    if args[:1] == ["login"]:
        print("Open https://auth.openai.com/codex/device?x=1 and enter ABCD-12345", flush=True); time.sleep(0.5); sys.exit(0)
    record(sys.stdin.read())
    out({"type": "thread.started", "thread_id": "t"}); out({"type": "turn.started"})
    if mode == "fail":
        out({"type": "turn.failed", "error": {"message": "usage limit reached"}}); sys.exit(1)
    out({"type": "item.completed", "item": {"id": "r", "type": "reasoning", "text": "secret thoughts"}})
    out({"type": "item.completed", "item": {"id": "m1", "type": "agent_message", "text": "Hello from Codex."}})
    out({"type": "turn.completed", "usage": {}})
elif name == "gemini":
    record(sys.stdin.read())
    out({"type": "init", "session_id": "s", "model": "gemini-2.5-pro"})
    out({"type": "message", "role": "user", "content": "ignored"})
    for part in ("Hello ", "from ", "Gemini."):
        out({"type": "message", "role": "assistant", "content": part, "delta": True})
    out({"type": "result", "status": "success", "stats": {}})
elif name == "cursor-agent":
    if args[:1] == ["status"]:
        print("Logged in as dana@example.com"); sys.exit(0)
    record()
    out({"type": "system", "subtype": "init", "model": "auto"})
    if mode == "partial":
        out({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Hello "}]}, "timestamp_ms": 1})
        out({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Cursor."}]}, "timestamp_ms": 2})
        out({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Hello Cursor."}]}, "timestamp_ms": 3, "model_call_id": "c"})
    out({"type": "result", "subtype": "success", "is_error": False, "result": "Hello Cursor."})
"""


def _fake_clis(tmp: str) -> dict:
    import stat
    body = FAKE_CLI.replace("#!PYTHON", "#!" + sys.executable)
    paths = {}
    for n in ("codex", "gemini", "cursor-agent"):
        path = Path(tmp) / n
        path.write_text(body)
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
        paths[n] = str(path)
    return {"CODEX_BIN": paths["codex"], "GEMINI_BIN": paths["gemini"], "CURSOR_BIN": paths["cursor-agent"],
            "FAKE_LOG": str(Path(tmp) / "log.jsonl"), "OPENAI_API_KEY": "sk-fake-should-not-pass",
            "GEMINI_API_KEY": "fake-gemini", "CURSOR_API_KEY": "fake-cursor", "OPENROUTER_API_KEY": "or-kept"}


def _log(tmp: str) -> list[dict]:
    import json
    p = Path(tmp) / "log.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


async def test_subscription_cli_seats():
    from council import providers
    from council.config import Seat

    async def run(seat, prompt="What is 2+2?"):
        return "".join([c async for c in providers.stream(seat, "Be brief.", [{"role": "user", "content": prompt}])])

    with tempfile.TemporaryDirectory() as tmp, _env(**_fake_clis(tmp)):
        assert providers.credential_problem("codex_cli") is None
        assert await run(Seat("codex_cli", "gpt-5.5")) == "Hello from Codex."
        assert await run(Seat("gemini_cli", "default")) == "Hello from Gemini."
        assert await run(Seat("cursor_cli", "auto")) == "Hello Cursor."  # result event fallback
        with _env(FAKE_MODE="partial"):
            assert await run(Seat("cursor_cli", "auto")) == "Hello Cursor."  # partials, no duplicate
        assert await providers.complete(Seat("gemini_cli", "default"), "sys", "q") == "Hello from Gemini."
        with _env(FAKE_MODE="fail"):
            try:
                await run(Seat("codex_cli", "default"))
                raise AssertionError("expected failure")
            except providers.ProviderError as e:
                assert "usage limit reached" in str(e)
        log = _log(tmp)
        codex, gem, cur = log[0], log[1], log[2]
        assert codex["args"][:2] == ["exec", "--json"] and "read-only" in codex["args"] and codex["args"][-1] == "-"
        assert ["-m", "gpt-5.5"] == codex["args"][codex["args"].index("-m"):codex["args"].index("-m") + 2]
        assert "What is 2+2?" in codex["stdin"] and "Be brief." in codex["stdin"]
        assert "-m" not in gem["args"] and gem["args"][:2] == ["-o", "stream-json"] and "2+2" in gem["stdin"]
        assert "--mode" in cur["args"] and cur["args"][cur["args"].index("--mode") + 1] == "ask"
        assert "2+2" in cur["args"][-1] and "--model" not in cur["args"]
        for row in log:
            assert row["nested"] == "1" and Path(row["cwd"]).resolve() != Path.cwd().resolve()
        assert "OPENAI_API_KEY" not in codex["keys"] and "OPENROUTER_API_KEY" in codex["keys"]
        assert "GEMINI_API_KEY" not in gem["keys"] and "CURSOR_API_KEY" not in cur["keys"]
    with _env(CODEX_BIN="/nonexistent/codex-cli"):
        assert "not installed" in providers.credential_problem("codex_cli")


async def test_connections_status_and_login():
    from council import connections

    with tempfile.TemporaryDirectory() as tmp, _env(**_fake_clis(tmp), GEMINI_CLI_HOME=tmp):
        connections._cache.clear()
        codex = await connections.status("codex", fresh=True)
        assert codex["status"] == "connected" and codex["method"] == "chatgpt"
        cur = await connections.status("cursor", fresh=True)
        assert cur["status"] == "connected" and cur["account"] == "dana@example.com"
        gem = await connections.status("gemini", fresh=True)
        assert gem["status"] == "signed_out" and not gem["can_login_here"]
        (Path(tmp) / ".gemini").mkdir()
        (Path(tmp) / ".gemini" / "oauth_creds.json").write_text("{}")
        assert (await connections.status("gemini", fresh=True))["status"] == "connected"
        flow = await connections.start_login("codex")
        assert flow["url"].startswith("https://auth.openai.com/") and flow["code"] == "ABCD-12345"
        await connections._logins["codex"]["task"]
        assert connections._logins["codex"]["state"] == "done"
        rows = connections.api_keys()
        assert {r["provider"] for r in rows} >= {"openrouter", "moonshot", "zai", "nvidia", "aigateway"}
        assert all(set(r) == {"provider", "name", "key", "set", "url", "kind"} for r in rows)
        assert next(r for r in rows if r["provider"] == "openrouter")["set"] is True
    connections._cache.clear()
    connections._logins.clear()


def test_web_connections_routes():
    from council import connections

    with tempfile.TemporaryDirectory() as tmp, _env(**_fake_clis(tmp), GEMINI_CLI_HOME=tmp):
        connections._cache.clear()
        c = _client()
        data = c.get("/api/connections").json()
        keys = {s["key"]: s for s in data["subscriptions"]}
        assert set(keys) == {"claude", "codex", "gemini", "cursor"} and keys["codex"]["status"] == "connected"
        assert "sk-fake" not in str(data) and "or-kept" not in str(data)
        assert c.post("/api/connections/codex/check").status_code == 403  # no X-Council header
        h = {"X-Council": "1"}
        assert c.post("/api/connections/codex/check", headers=h).json()["status"] == "connected"
        assert c.post("/api/connections/nope/check", headers=h).status_code == 404
        r = c.post("/api/connections/gemini/login", headers=h).json()
        assert r["flow"]["state"] == "terminal"
        cat = c.get("/api/catalog").json()
        gem = next(m for m in cat["models"] if m["id"] == "gemini_cli:default")
        assert gem["via"] == "subscription" and gem["ready"] is False  # installed but not signed in
    connections._cache.clear()


def _or_fixture() -> list[dict]:
    """Rows shaped like OpenRouter /api/v1/models."""
    import time as _t

    now = int(_t.time())
    day = 86400

    def row(mid, name, age_days, pin="0.000001", pout="0.000004", out=("text",)):
        return {"id": mid, "name": name, "created": now - age_days * day, "context_length": 200000,
                "pricing": {"prompt": pin, "completion": pout},
                "architecture": {"input_modalities": ["text"], "output_modalities": list(out)}}

    return [
        row("moonshotai/kimi-k2.6", "MoonshotAI: Kimi K2.6", 200), row("moonshotai/kimi-k3.1", "MoonshotAI: Kimi K3.1", 5),
        row("z-ai/glm-5.1", "Z.ai: GLM 5.1", 300), row("z-ai/glm-5.2", "Z.ai: GLM 5.2", 20),
        row("z-ai/glm-5.2-air", "Z.ai: GLM 5.2 Air", 20),
        row("openai/gpt-6.1-terra", "OpenAI: GPT-6.1 Terra", 7), row("openai/gpt-6.1-terra-pro", "OpenAI: GPT-6.1 Terra Pro", 7),
        row("openai/gpt-6.1-terra-batch", "OpenAI: GPT-6.1 Terra (batch)", 7), row("openai/gpt-6.1-mini", "OpenAI: GPT-6.1 Mini", 8),
        row("openai/gpt-5.5", "OpenAI: GPT-5.5", 220), row("openai/gpt-image-2", "OpenAI: GPT Image 2", 1, out=("image",)),
        row("openai/text-embedding-4", "OpenAI: Embedding 4", 2),
        row("google/gemini-3.5-pro", "Google: Gemini 3.5 Pro", 30), row("google/gemini-3.5-flash", "Google: Gemini 3.5 Flash", 30),
        row("anthropic/claude-sonnet-5.5", "Anthropic: Claude Sonnet 5.5", 40), row("deepseek/deepseek-v4.1", "DeepSeek: V4.1", 12),
        row("deepseek/deepseek-v4.1-flash", "DeepSeek: V4.1 Flash", 12), row("qwen/qwen4-max", "Qwen: Qwen4 Max", 25),
        row("x-ai/grok-5", "xAI: Grok 5", 50), row("nvidia/nemotron-3.5-ultra", "NVIDIA: Nemotron 3.5 Ultra", 3),
        row("nvidia/nemotron-3.5-transcribe", "NVIDIA: Nemotron 3.5 Transcribe", 3),
        row("particle-ai/particle-1", "Particle-1 (DeepSeek fine tune)", 4), row("moonshotai/kimi-k3.1:free", "Kimi K3.1 (free)", 5),
        row("liquid/d1-latest", "LiquidAI: d1 Latest", 1),
    ]


def test_live_models_latest_by_family():
    rows = live_models.normalize(_or_fixture())
    ids = {r["id"] for r in live_models.text_models(rows)}
    assert "openai/gpt-image-2" not in ids and "openai/gpt-6.1-terra-batch" not in ids
    assert "openai/text-embedding-4" not in ids and "nvidia/nemotron-3.5-transcribe" not in ids
    assert "moonshotai/kimi-k3.1:free" not in ids and "liquid/d1-latest" not in ids
    fams = live_models.latest_by_family(rows)
    assert fams["kimi"]["flagship"]["id"] == "moonshotai/kimi-k3.1"
    assert fams["glm"]["flagship"]["id"] == "z-ai/glm-5.2" and fams["glm"]["fast"]["id"] == "z-ai/glm-5.2-air"
    assert fams["openai"]["flagship"]["id"] == "openai/gpt-6.1-terra"  # base variant beats -pro of the same release
    assert fams["openai"]["fast"]["id"] == "openai/gpt-6.1-mini"
    assert fams["deepseek"]["fast"]["id"] == "deepseek/deepseek-v4.1-flash"
    assert "other" not in fams and all(r["id"] != "particle-ai/particle-1" for f in fams.values() for r in f["all"])
    assert fams["openai"]["flagship"]["price_in"] == 1.0 and fams["openai"]["flagship"]["price_out"] == 4.0
    with _env(COUNCIL_LATEST_SKIP="terra$"):
        assert live_models.latest_by_family(rows)["openai"]["flagship"]["id"] == "openai/gpt-6.1-terra-pro"


async def test_aliases_and_newest_preset():
    from council import catalog, providers
    from council.config import Seat

    live_models.set_rows([], save=False)
    live_models._mem["rows"] = None
    assert live_models.resolve_seat(Seat("openrouter", "@kimi")).model == live_models.FALLBACK["kimi"][0]  # offline
    live_models.set_rows(live_models.normalize(_or_fixture()), save=False)
    try:
        assert live_models.resolve_seat(Seat("openrouter", "@kimi")).model == "moonshotai/kimi-k3.1"
        assert live_models.resolve_seat(Seat("openrouter", "@glm-fast")).model == "z-ai/glm-5.2-air"
        assert live_models.resolve_seat(Seat("openrouter", "@grok")).model == "x-ai/grok-5"
        assert live_models.resolve_seat(Seat("openrouter", "@nope")).model == "@nope"
        assert live_models.resolve_seat(Seat("openai", "gpt-5.5")).model == "gpt-5.5"
        try:
            await providers.complete(Seat("openrouter", "@nope"), "", "hi")
            raise AssertionError("expected an alias error")
        except providers.ProviderError as e:
            assert "unknown model alias" in str(e)
        newest = live_models.newest()
        assert len(newest) == 8 and len({catalog.family(parse_seats(x)[0]) for x in newest}) == 8
        assert newest[:3] == ["openrouter:openai/gpt-6.1-terra", "openrouter:google/gemini-3.5-pro",
                              "openrouter:anthropic/claude-sonnet-5.5"]
        with _env(OPENROUTER_API_KEY="or-test", COUNCIL_SEATS="openrouter:@kimi,openrouter:@glm,mock:alpha"):
            c = catalog.catalog()
            pre = {p["key"]: p for p in c["presets"]}
            assert c["presets"][0]["key"] == "newest" and len(pre["newest"]["seats"]) == 8
            # The local Claude CLI is installed and logged in here, so the plan takes the Claude seat.
            if providers.credential_problem("claude_cli") is None:
                assert "claude_cli:sonnet" in pre["newest"]["seats"] and pre["newest"]["chair"] == "claude_cli:sonnet"
            assert pre["council"]["seats"][:2] == ["openrouter:moonshotai/kimi-k3.1", "openrouter:z-ai/glm-5.2"]
            kimi = next(g for g in c["groups"] if g["family"] == "kimi")
            assert kimi["newest"]["name"] == "Kimi K3.1" and kimi["models"][0]["id"] == "openrouter:moonshotai/kimi-k3.1"
            assert kimi["models"][0]["new"] is True and kimi["models"][0]["created"] > 0
            assert all(m["id"] != "openrouter:openai/gpt-5-mini" for m in c["models"])  # stale curated id dropped
            assert len(pre["mine"]["seats"]) <= 8
        with _env(COUNCIL_SEATS="openrouter:@kimi,mock:alpha", OPENROUTER_API_KEY="or-test"):
            active, _, _ = engine.roster("general")
            assert active[0].id == "openrouter:moonshotai/kimi-k3.1"  # the run and its transcript name the real model
        assert (await providers.list_models("openrouter"))[0] == "nvidia/nemotron-3.5-ultra"  # newest first, text only
    finally:
        live_models._mem["rows"] = None


if __name__ == "__main__":
    failed = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                asyncio.run(fn()) if asyncio.iscoroutinefunction(fn) else fn()
                print("ok", name)
            except Exception as e:
                failed += 1
                print("FAIL", name, type(e).__name__, e)
    if failed:
        print(f"{failed} failed")
        sys.exit(1)
    print("all passed")
