"""Configuration. Everything is driven by .env (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
CHATS_DIR = ROOT / "chats"
load_dotenv(ROOT / ".env")

# One OpenRouter key opens several model families, so the default council is
# Claude on the subscription plus OpenAI, Kimi, GLM, DeepSeek and Nemotron via
# OpenRouter. Model ids move fast: check them with scripts/models.py openrouter.
# @family means the newest flagship of that family on OpenRouter, resolved on
# every run from the live model list (see live_models.py), so it never goes stale.
DEFAULT_SEATS = (
    "claude_cli:sonnet,"
    "openrouter:@openai,"
    "openrouter:@kimi,"
    "openrouter:@glm,"
    "openrouter:@deepseek,"
    "openrouter:@nemotron"
)

# Must match roles.DOMAINS (a test checks it). Kept here to avoid an import cycle.
DOMAIN_KEYS = ("general", "stock", "longterm", "product")


def env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def env_int(name: str, default: int) -> int:
    try:
        return int(env(name, str(default)))
    except ValueError:
        return default


def env_float(name: str, default: float) -> float:
    try:
        return float(env(name, str(default)))
    except ValueError:
        return default


def env_bool(name: str, default: bool) -> bool:
    raw = env(name).lower()
    if not raw:
        return default
    return raw in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Seat:
    """One chair at the table: a provider plus a model id."""

    provider: str
    model: str

    @property
    def id(self) -> str:
        return f"{self.provider}:{self.model}"

    @property
    def label(self) -> str:
        return f"{self.provider}/{self.model.split('/')[-1]}"


def parse_seats(raw: str) -> list[Seat]:
    """Parse provider:model entries. Only the first colon splits, so model ids
    that contain colons (for example OpenRouter :free variants) stay intact."""
    seats: list[Seat] = []
    for part in raw.replace("\n", ",").split(","):
        part = part.strip()
        if ":" not in part:
            continue
        provider, model = part.split(":", 1)
        provider, model = provider.strip().lower(), model.strip()
        if provider and model:
            seats.append(Seat(provider, model))
    return seats


@dataclass(frozen=True)
class Roster:
    """Who sits at the table for one domain, and where each list came from."""

    domain: str
    seats: tuple[Seat, ...]
    chair: Seat | None
    swarm_seats: tuple[Seat, ...]
    review_seats: tuple[Seat, ...]
    sources: dict[str, str] = field(default_factory=dict, compare=False, hash=False)


def _first_set(*names: str) -> tuple[str, str]:
    """Value and name of the first env var that is set and not empty."""
    for n in names:
        v = env(n)
        if v:
            return v, n
    return "", ""


def resolve_roster(domain: str = "general") -> Roster:
    """Per domain lists win, then the shared list, then the built in default."""
    d = (domain or "general").strip().lower()
    up = d.upper()
    raw, src = _first_set(f"COUNCIL_SEATS_{up}", "COUNCIL_SEATS")
    seats = tuple(parse_seats(raw)) if raw else ()
    if not seats:
        seats, src = tuple(parse_seats(DEFAULT_SEATS)), "built in default"
    craw, csrc = _first_set(f"COUNCIL_CHAIR_{up}", "COUNCIL_CHAIR")
    chairs = parse_seats(craw)
    chair = chairs[0] if chairs else None
    sraw, ssrc = _first_set("COUNCIL_SWARM_SEATS")
    swarm = tuple(parse_seats(sraw)) or seats
    rraw, rsrc = _first_set("COUNCIL_REVIEW_SEATS")
    review = tuple(parse_seats(rraw)) or seats
    sources = {
        "seats": src,
        "chair": csrc if chair else "first working seat",
        "swarm": ssrc if sraw and parse_seats(sraw) else "same as seats",
        "review": rsrc if rraw and parse_seats(rraw) else "same as seats",
    }
    return Roster(d, seats, chair, swarm, review, sources)


def configured_seats(domain: str | None = None) -> list[Seat]:
    return list(resolve_roster(domain or "general").seats)


def configured_chair(domain: str | None = None) -> Seat | None:
    return resolve_roster(domain or "general").chair
