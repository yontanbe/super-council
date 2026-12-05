"""Live model list from OpenRouter, so the picker always shows the newest
version of every model family, and seat aliases like openrouter:@kimi resolve
to the newest Kimi at run time.

OpenRouter's /models endpoint is public, no key needed. The list is cached in
memory and in .cache/openrouter_models.json for COUNCIL_LATEST_TTL seconds.
When the network is down the last cache is used, then the curated fallback.
"""
from __future__ import annotations

import json
import re
import time

import httpx

from .config import ROOT, Seat, env, env_int

CACHE_PATH = ROOT / ".cache" / "openrouter_models.json"

# Alias name -> catalog family key.
ALIASES = {
    "openai": "openai", "gpt": "openai", "claude": "claude", "anthropic": "claude", "gemini": "google",
    "google": "google", "kimi": "kimi", "moonshot": "kimi", "glm": "glm", "zai": "glm", "deepseek": "deepseek",
    "qwen": "qwen", "grok": "xai", "xai": "xai", "nemotron": "nvidia", "nvidia": "nvidia", "mistral": "mistral",
    "llama": "meta", "meta": "meta", "sonar": "perplexity", "perplexity": "perplexity",
}
# Only models published by the lab itself count for its family, not fine tunes.
OWNERS = {
    "openai": "openai", "anthropic": "claude", "google": "google", "moonshotai": "kimi", "z-ai": "glm",
    "deepseek": "deepseek", "qwen": "qwen", "x-ai": "xai", "nvidia": "nvidia", "mistralai": "mistral",
    "meta-llama": "meta", "perplexity": "perplexity",
}
# The order for the newest N quick pick; later ones are backups.
NEWEST_ORDER = ["openai", "google", "claude", "kimi", "glm", "deepseek", "qwen", "xai", "nvidia", "mistral",
                "meta", "perplexity"]
# Used when there is no live data and no cache.
FALLBACK = {
    "openai": ("openai/gpt-5.5", "openai/gpt-5-mini"), "claude": ("anthropic/claude-sonnet-4.5", "anthropic/claude-haiku-4.5"),
    "google": ("google/gemini-2.5-pro", "google/gemini-2.5-flash"), "kimi": ("moonshotai/kimi-k2.6", ""),
    "glm": ("z-ai/glm-5.1", "z-ai/glm-4.7-flash"), "deepseek": ("deepseek/deepseek-v4-pro", "deepseek/deepseek-v4-flash"),
    "qwen": ("qwen/qwen3-235b-a22b", ""), "xai": ("x-ai/grok-4", ""),
    "nvidia": ("nvidia/nemotron-3-super-120b-a12b", ""),
}
FAST_RE = re.compile(r"(?:^|[-_.])(mini|flash|lite|nano|haiku|air|small|turbo|instant|tiny)(?:$|[-_.])")
# Not council material: batch endpoints, redirects, free and special variants,
# speech, image, embeddings, search and coding specialists.
SKIP_RE = re.compile(r"batch|-latest$|^~|:free$|:extended$|:online$|:nitro$|:floor$|:exacto$|embed|rerank|"
                     r"guard|moderation|transcribe|tts|audio|realtime|image|deep-research|search|codex|ocr")
NEW_DAYS = 30
SAME_RELEASE = 3 * 86400

_mem: dict = {"rows": None, "at": 0.0, "failed": 0.0}
RETRY_AFTER = 600


def _price(v) -> float | None:
    try:
        return round(float(v) * 1_000_000, 4)
    except (TypeError, ValueError):
        return None


def normalize(raw: list) -> list[dict]:
    """OpenRouter /models rows -> the fields the council uses."""
    rows = []
    for x in raw or []:
        if not isinstance(x, dict) or not x.get("id"):
            continue
        arch = x.get("architecture") or {}
        pricing = x.get("pricing") or {}
        rows.append({
            "id": str(x["id"]), "name": str(x.get("name") or x["id"]), "created": int(x.get("created") or 0),
            "context": int(x.get("context_length") or 0),
            "price_in": _price(pricing.get("prompt")), "price_out": _price(pricing.get("completion")),
            "input": list(arch.get("input_modalities") or ["text"]),
            "output": list(arch.get("output_modalities") or ["text"]),
        })
    return rows


def _skip_extra() -> re.Pattern | None:
    raw = env("COUNCIL_LATEST_SKIP")
    try:
        return re.compile(raw, re.I) if raw else None
    except re.error:
        return None


def text_models(rows: list[dict]) -> list[dict]:
    """Chat models that answer in text, without batch, redirect and special variants."""
    extra = _skip_extra()
    out = []
    for r in rows:
        mid = r["id"].lower()
        if r["output"] != ["text"] or "(batch)" in r["name"].lower() or SKIP_RE.search(mid):
            continue
        if extra and (extra.search(mid) or extra.search(r["name"])):
            continue
        out.append(r)
    return out


def family_of(model_id: str) -> str | None:
    return OWNERS.get(model_id.split("/", 1)[0].lower()) if "/" in model_id else None


def is_fast(model_id: str) -> bool:
    return bool(FAST_RE.search(model_id.split("/")[-1].lower()))


def _newest(rows: list[dict]) -> dict | None:
    """Newest release; models released within a few days of it count as the
    same release and the base variant (shortest id) wins over -pro, -max..."""
    if not rows:
        return None
    top = max(r["created"] for r in rows)
    same = [r for r in rows if top - r["created"] <= SAME_RELEASE]
    return min(same, key=lambda r: (len(r["id"]), -r["created"]))


def latest_by_family(rows: list[dict]) -> dict[str, dict]:
    """{family: {flagship, fast, all (newest first)}} from live rows."""
    fams: dict[str, list[dict]] = {}
    for r in text_models(rows):
        f = family_of(r["id"])
        if f:
            fams.setdefault(f, []).append(r)
    out = {}
    for f, items in fams.items():
        items.sort(key=lambda r: (-r["created"], r["id"]))
        out[f] = {"flagship": _newest([r for r in items if not is_fast(r["id"])]),
                  "fast": _newest([r for r in items if is_fast(r["id"])]), "all": items}
    return out


# ------------------------------------------------------------------ cache

def _ttl() -> int:
    return max(60, env_int("COUNCIL_LATEST_TTL", 6 * 3600))


def cached_rows() -> list[dict] | None:
    """Whatever we have, fresh or not. No network."""
    if _mem["rows"] is not None:
        return _mem["rows"]
    try:
        data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        _mem["rows"], _mem["at"] = data["rows"], float(data["at"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return _mem["rows"]


def set_rows(rows: list[dict], save: bool = True) -> None:
    _mem["rows"], _mem["at"] = rows, time.time()
    if save:
        try:
            CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            CACHE_PATH.write_text(json.dumps({"at": _mem["at"], "rows": rows}), encoding="utf-8")
        except OSError:
            pass


def is_fresh() -> bool:
    return cached_rows() is not None and time.time() - _mem["at"] < _ttl()


async def fetch_openrouter(timeout: float = 20) -> list[dict]:
    from .providers import compat_info

    base = compat_info("openrouter")[0].rstrip("/")
    async with httpx.AsyncClient(timeout=timeout) as client:
        r = await client.get(base + "/models")
    r.raise_for_status()
    return normalize(r.json().get("data") or [])


async def ensure(force: bool = False) -> list[dict] | None:
    """Fresh rows when the network allows, otherwise the cache. Never raises."""
    if env("COUNCIL_LATEST", "on").lower() in ("0", "off", "false", "no"):
        return cached_rows()
    if not force and (is_fresh() or time.time() - _mem["failed"] < RETRY_AFTER):
        return cached_rows()
    try:
        rows = await fetch_openrouter()
        if rows:
            set_rows(rows)
    except Exception:
        _mem["failed"] = time.time()  # offline: use the cache, retry in a while
    return cached_rows()


# ------------------------------------------------------------------ aliases and picks

def latest() -> dict[str, dict]:
    rows = cached_rows()
    return latest_by_family(rows) if rows else {}


def pick(family: str, fast: bool = False) -> str:
    """Newest model id for a family, from live data or the fallback list."""
    info = latest().get(family)
    if info:
        hit = info["fast" if fast else "flagship"] or (info["flagship"] if fast else info["fast"])
        if hit:
            return hit["id"]
    flag, quick = FALLBACK.get(family, ("", ""))
    return (quick or flag) if fast else flag


def parse_alias(model: str) -> tuple[str, bool] | None:
    """@kimi -> (kimi family, False); @glm-fast -> (glm family, True)."""
    if not model.startswith("@"):
        return None
    name = model[1:].lower().strip()
    fast = name.endswith("-fast")
    name = name[:-5] if fast else name
    fam = ALIASES.get(name)
    return (fam, fast) if fam else None


def resolve_seat(seat: Seat) -> Seat:
    """openrouter:@kimi -> openrouter:<newest kimi id>. Other seats unchanged.
    An alias that cannot be resolved stays as it is (and fails with a clear error)."""
    parsed = parse_alias(seat.model)
    if not parsed or seat.provider != "openrouter":
        return seat
    mid = pick(*parsed)
    return Seat(seat.provider, mid) if mid else seat


def resolved_roster(r):
    """A Roster with every alias seat resolved (no network)."""
    from dataclasses import replace

    fix = resolve_seat
    return replace(r, seats=tuple(fix(s) for s in r.seats), chair=fix(r.chair) if r.chair else None,
                   swarm_seats=tuple(fix(s) for s in r.swarm_seats), review_seats=tuple(fix(s) for s in r.review_seats))


def newest(count: int | None = None) -> list[str]:
    """openrouter ids of the newest flagship from `count` different families."""
    count = max(2, min(count or env_int("COUNCIL_LATEST_COUNT", 8), 12))
    out = []
    for fam in NEWEST_ORDER:
        mid = pick(fam)
        if mid:
            out.append(f"openrouter:{mid}")
        if len(out) >= count:
            break
    return out


def summary_lines() -> list[str]:
    """One line per family: flagship, fast model, release date, price."""
    fams = latest()
    if not fams:
        return ["  no live list yet (offline); aliases use the built in fallback"]
    lines = []
    for fam in NEWEST_ORDER:
        info = fams.get(fam)
        if not info:
            continue
        parts = []
        for kind in ("flagship", "fast"):
            r = info[kind]
            if r:
                date = time.strftime("%Y-%m-%d", time.gmtime(r["created"])) if r["created"] else "?"
                price = f", ${r['price_in']:g} in / ${r['price_out']:g} out per M" if r["price_in"] is not None and r["price_out"] is not None else ""
                parts.append(f"{kind} {r['id']} ({date}{price})")
        lines.append(f"  - @{_alias_name(fam)}: " + "; ".join(parts))
    return lines


def _alias_name(fam: str) -> str:
    return {"google": "gemini", "xai": "grok", "nvidia": "nemotron", "meta": "llama", "perplexity": "sonar"}.get(fam, fam)
