"""Run the council without Claude Code: python -m council.cli debate "question" """
from __future__ import annotations

import argparse
import asyncio

from . import engine, scrapers
from .providers import list_models


def _csv(raw: str) -> list[str]:
    return [x.strip() for x in (raw or "").replace(" ", ",").split(",") if x.strip()]


async def _run(a: argparse.Namespace) -> None:
    if a.cmd == "models":
        print("\n".join(await list_models(a.provider)))
        return
    key = engine.domain_key(a.domain)
    if a.cmd == "research":
        print(await scrapers.build_evidence(key, a.question, _csv(a.tickers), _csv(a.urls)))
        return

    async def log(m: str) -> None:
        print(f"... {m}", flush=True)

    if a.cmd == "debate":
        ev = await scrapers.build_evidence(key, a.question, _csv(a.tickers), _csv(a.urls), research=not a.no_research)
        print(await engine.debate(a.question, key, a.rounds, ev, True, log))
    elif a.cmd == "swarm":
        ev = ""
        if a.tickers or a.urls:
            ev = await scrapers.build_evidence(key, a.question, _csv(a.tickers), _csv(a.urls), research=False)
        print(await engine.swarm(a.question, key, a.workers, ev, not a.no_research, a.review, True, log))


def main() -> None:
    p = argparse.ArgumentParser(prog="council")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("debate", "swarm", "research"):
        s = sub.add_parser(name)
        s.add_argument("question")
        s.add_argument("--domain", default="general")
        s.add_argument("--tickers", default="")
        s.add_argument("--urls", default="")
        if name != "research":
            s.add_argument("--no-research", action="store_true")
        if name == "debate":
            s.add_argument("--rounds", type=int, default=2)
        if name == "swarm":
            s.add_argument("--workers", type=int, default=8)
            s.add_argument("--review", action="store_true")
    m = sub.add_parser("models")
    m.add_argument("provider")
    asyncio.run(_run(p.parse_args()))


if __name__ == "__main__":
    main()
