"""Run the council without Claude Code: python -m council.cli debate "question" """
from __future__ import annotations

import argparse
import asyncio

from . import engine, runs, scrapers, templates
from .providers import list_models


def _csv(raw: str) -> list[str]:
    return [x.strip() for x in (raw or "").replace(" ", ",").split(",") if x.strip()]


async def _connect(key: str) -> None:
    import subprocess

    from . import connections
    from .providers import cli_bin, cli_env

    if not key:
        print("Subscriptions and keys on this machine:")
        print("\n".join(connections.summary_lines(await connections.all_status(fresh=True))))
        print("\nSign in with: python -m council.cli connect claude|codex|gemini|cursor")
        return
    c = connections.CONNECTIONS.get(key)
    if not c:
        raise SystemExit("unknown connection, use claude, codex, gemini or cursor")
    exe = cli_bin(c["provider"])
    if not exe:
        raise SystemExit(f"{c['name']} CLI is not installed. Install it with:\n  {c['install']}")
    child = cli_env(c["provider"])
    child.pop("COUNCIL_NESTED", None)
    if c["login_args"] is None:
        print("Gemini CLI opens now. Choose Login with Google, finish in the browser, then type /quit.")
    subprocess.run([exe, *(c["login_args"] or [])], env=child)
    st = await connections.status(key, fresh=True)
    print(f"{c['name']}: {st['status']}" + (f" as {st['account']}" if st["account"] else ""))


async def _run(a: argparse.Namespace) -> None:
    if a.cmd == "connect":
        await _connect(a.key)
        return
    if a.cmd == "models":
        if a.latest:
            from . import live_models

            await live_models.ensure(force=True)
            print("\n".join(live_models.summary_lines()))
            return
        print("\n".join(await list_models(a.provider)))
        return
    if a.cmd == "templates":
        for t in templates.TEMPLATES.values():
            print(f"{t.key:10} {t.title}. {t.tagline}")
            print("           fields: " + ", ".join(f.key + ("*" if f.required else "") for f in t.fields))
        return
    if a.cmd == "template":
        t = templates.get(a.key)
        if not t:
            raise SystemExit("unknown template, see: python -m council.cli templates")
        inputs = dict(x.split("=", 1) for x in a.set if "=" in x)

        async def tlog(m: str) -> None:
            print(f"... {m}", flush=True)

        research = None if a.research is None else a.research == "on"
        print(await templates.run(t, inputs, a.mode, a.rounds, a.workers, research, True, True, tlog, "full", a.depth))
        return
    if a.cmd == "ui":
        import sys

        from . import web

        sys.argv = ["council-ui", "--port", str(a.port)] + (["--open"] if a.open else [])
        web.main()
        return
    if a.cmd == "doctor":
        print(await engine.doctor(a.domain, a.scrapers))
        return
    if a.cmd == "runs":
        if a.name:
            print(runs.read_run(a.name, a.section))
        else:
            for r in runs.list_runs(a.n):
                print(f"{r['name']} | {r.get('mode', '')} | {r.get('domain', '')} | {r.get('question', '')[:80]}")
        return
    key = engine.domain_key(a.domain)
    if a.cmd == "research":
        print(await scrapers.build_evidence(key, a.question, _csv(a.tickers), _csv(a.urls), depth=a.depth))
        return

    async def log(m: str) -> None:
        print(f"... {m}", flush=True)

    if a.cmd == "debate":
        dk = scrapers.depth_key(a.depth)
        ev = await scrapers.build_evidence(key, a.question, _csv(a.tickers), _csv(a.urls), research=not a.no_research, depth=dk)
        print(await engine.debate(a.question, key, a.rounds, ev, True, log, a.cross_exam or None, "full", dk,
                                  followup=not a.no_research and dk == "deep"))
    elif a.cmd == "swarm":
        ev = ""
        if a.tickers or a.urls:
            ev = await scrapers.build_evidence(key, a.question, _csv(a.tickers), _csv(a.urls), research=False, depth=a.depth)
        print(await engine.swarm(a.question, key, a.workers, ev, not a.no_research, a.review, True, log, "full", a.depth))
    elif a.cmd == "deep":
        ev = await scrapers.build_evidence(key, a.question, _csv(a.tickers), _csv(a.urls), research=not a.no_research, depth="deep")
        print(await engine.deep(a.question, key, a.workers, a.rounds, ev, not a.no_research, True, True, log, "full", "deep"))


def main() -> None:
    p = argparse.ArgumentParser(prog="council")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("debate", "swarm", "deep", "research"):
        s = sub.add_parser(name)
        s.add_argument("question")
        s.add_argument("--domain", default="general")
        s.add_argument("--tickers", default="")
        s.add_argument("--urls", default="")
        if name != "deep":
            s.add_argument("--depth", choices=("quick", "standard", "deep"), default="")
        if name != "research":
            s.add_argument("--no-research", action="store_true")
        if name in ("debate", "deep"):
            s.add_argument("--rounds", type=int, default=2)
        if name == "debate":
            s.add_argument("--cross-exam", action="store_true")
        if name in ("swarm", "deep"):
            s.add_argument("--workers", type=int, default=8 if name == "swarm" else 6)
        if name == "swarm":
            s.add_argument("--review", action="store_true")
    m = sub.add_parser("models")
    m.add_argument("provider", nargs="?", default="openrouter")
    m.add_argument("--latest", action="store_true", help="newest flagship and fast model per family (OpenRouter)")
    cn = sub.add_parser("connect", help="show or sign in to Claude, ChatGPT (Codex), Gemini and Cursor plans")
    cn.add_argument("key", nargs="?", default="", choices=("", "claude", "codex", "gemini", "cursor"))
    d = sub.add_parser("doctor")
    d.add_argument("--domain", default="")
    d.add_argument("--scrapers", action="store_true")
    sub.add_parser("templates")
    tp = sub.add_parser("template")
    tp.add_argument("key")
    tp.add_argument("--set", action="append", default=[], help="field=value, repeat for each field")
    tp.add_argument("--mode", default="")
    tp.add_argument("--rounds", type=int, default=0)
    tp.add_argument("--workers", type=int, default=6)
    tp.add_argument("--research", choices=("on", "off"), default=None)
    tp.add_argument("--depth", choices=("quick", "standard", "deep"), default="")
    u = sub.add_parser("ui")
    u.add_argument("--port", type=int, default=8765)
    u.add_argument("--open", action="store_true")
    r = sub.add_parser("runs")
    r.add_argument("name", nargs="?", default="")
    r.add_argument("--section", default="")
    r.add_argument("-n", type=int, default=20)
    asyncio.run(_run(p.parse_args()))


if __name__ == "__main__":
    main()
