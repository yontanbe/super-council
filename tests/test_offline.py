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
    "OLLAMA_BASE_URL": "",
})

from council import config, edgar, engine, runs, scrapers  # noqa: E402
from council.config import DEFAULT_SEATS, parse_seats, resolve_roster  # noqa: E402
from council.providers import compat_info, credential_problem, redact  # noqa: E402

config.RUNS_DIR = Path(tempfile.mkdtemp(prefix="council-runs-"))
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
    families = {x.model.split("/")[0] for x in ors}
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
    assert "mock:critic" in out and "search chain" in out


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
        assert c.get("/").status_code == 200 and "app.js" in c.get("/").text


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
