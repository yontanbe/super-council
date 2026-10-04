"""Offline smoke tests. No API keys and no network needed: uses the mock provider.
Run: .venv/bin/python tests/test_offline.py"""
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["COUNCIL_SEATS"] = "mock:alpha,mock:beta,mock:gamma,mock:fail"
os.environ["COUNCIL_CHAIR"] = "mock:alpha"

from council import engine, scrapers  # noqa: E402
from council.config import parse_seats  # noqa: E402


def test_parse_seats():
    s = parse_seats("openrouter:deepseek/deepseek-r1:free, openai:gpt-5\nhf:Qwen/Qwen3")
    assert [x.provider for x in s] == ["openrouter", "openai", "hf"]
    assert s[0].model == "deepseek/deepseek-r1:free"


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


async def test_debate():
    out = await engine.debate("Is this idea any good?", "product", rounds=2)
    assert "## Round 2" in out and "Chair synthesis" in out
    assert "mock failure" in out  # the failing seat is reported, not fatal
    assert "mock/alpha" in out


async def test_swarm():
    out = await engine.swarm("Long term outlook?", "longterm", workers=4, research=False, review=True)
    assert "## Worker reports" in out and "## Review notes" in out and "Chair synthesis" in out


async def test_server_tools():
    from council import server

    names = {t.name for t in await server.mcp.list_tools()}
    expected = {"council_status", "council_debate", "council_swarm", "council_research",
                "web_search", "fetch_page", "stock_snapshot", "community_search",
                "apify_run", "list_provider_models"}
    assert expected <= names, expected - names
    await server.mcp.call_tool("council_status", {})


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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            asyncio.run(fn()) if asyncio.iscoroutinefunction(fn) else fn()
            print("ok", name)
    print("all passed")
