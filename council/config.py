"""Configuration. Everything is driven by .env (see .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
load_dotenv(ROOT / ".env")

DEFAULT_SEATS = (
    "claude_cli:sonnet,openai:gpt-5,gemini:gemini-2.5-pro,"
    "openrouter:deepseek/deepseek-r1"
)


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


def configured_seats() -> list[Seat]:
    return parse_seats(env("COUNCIL_SEATS", DEFAULT_SEATS))


def configured_chair() -> Seat | None:
    parsed = parse_seats(env("COUNCIL_CHAIR"))
    return parsed[0] if parsed else None
