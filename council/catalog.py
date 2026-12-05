"""The model catalog behind the chat page's model picker: every seat from
the rosters plus a curated list, grouped by model family, with a readable
name and whether the key for it is set."""
from __future__ import annotations

import re

import time

from . import live_models
from .config import DOMAIN_KEYS, Seat, parse_seats, resolve_roster
from .providers import CLI_BINS, credential_problem

# Subscription seats first: they use plans people already pay for.
SUBSCRIPTION = ["claude_cli:sonnet", "codex_cli:default", "gemini_cli:default", "cursor_cli:auto"]
CURATED = SUBSCRIPTION + [
    "claude_cli:opus", "claude_cli:haiku", "gemini_cli:gemini-2.5-pro", "gemini_cli:gemini-2.5-flash",
    "openrouter:openai/gpt-5.5", "openrouter:openai/gpt-5-mini",
    "openrouter:moonshotai/kimi-k2.6", "openrouter:moonshotai/kimi-k2-thinking",
    "openrouter:z-ai/glm-5.1", "openrouter:z-ai/glm-5.3", "openrouter:z-ai/glm-4.7-flash",
    "openrouter:deepseek/deepseek-v4-pro", "openrouter:deepseek/deepseek-v4-flash", "openrouter:deepseek/deepseek-r1",
    "openrouter:nvidia/nemotron-3-super-120b-a12b", "openrouter:nvidia/nemotron-3-ultra-550b-a55b",
    "openrouter:google/gemini-2.5-pro", "openrouter:qwen/qwen3-235b-a22b", "openrouter:x-ai/grok-4",
    "perplexity:sonar-pro", "gemini:gemini-2.5-pro", "ollama:llama3.1",
]
# A starter model for each direct API, shown once its key is set.
DIRECT = {"openai": "gpt-5.5", "anthropic": "claude-sonnet-5-5", "gemini": "gemini-2.5-flash",
          "deepseek": "deepseek-chat", "moonshot": "kimi-k2.6", "zai": "glm-5.1", "xai": "grok-4",
          "dashscope": "qwen-max", "mistral": "mistral-large-latest", "groq": "llama-3.3-70b-versatile",
          "aigateway": "openai/gpt-5.5", "together": "deepseek-ai/DeepSeek-V3"}
AGGREGATORS = {"openrouter", "aigateway", "together", "fireworks", "hf", "sambanova", "custom"}
LOCAL = {"ollama", "lmstudio"}
FAST = ["openrouter:deepseek/deepseek-v4-flash", "openrouter:z-ai/glm-4.7-flash", "openrouter:openai/gpt-5-mini",
        "claude_cli:haiku"]

FAMILIES = [  # key, label, order
    ("claude", "Claude"), ("openai", "OpenAI"), ("kimi", "Kimi"), ("glm", "GLM"), ("deepseek", "DeepSeek"),
    ("nvidia", "Nemotron"), ("google", "Gemini"), ("qwen", "Qwen"), ("xai", "Grok"), ("meta", "Llama"),
    ("mistral", "Mistral"), ("perplexity", "Perplexity"), ("cursor", "Cursor"), ("other", "Other"),
]
_PREFIX = {"openai": "openai", "moonshotai": "kimi", "z-ai": "glm", "zai": "glm", "thudm": "glm", "deepseek": "deepseek",
           "deepseek-ai": "deepseek", "nvidia": "nvidia", "google": "google", "qwen": "qwen", "x-ai": "xai",
           "meta-llama": "meta", "mistralai": "mistral", "perplexity": "perplexity", "anthropic": "claude"}
_KEYWORDS = [("kimi", "kimi"), ("glm", "glm"), ("nemotron", "nvidia"), ("deepseek", "deepseek"), ("qwen", "qwen"),
             ("llama", "meta"), ("gemma", "google"), ("gemini", "google"), ("gpt", "openai"), ("mistral", "mistral"),
             ("grok", "xai"), ("sonar", "perplexity"), ("claude", "claude")]
_UPPER = {"gpt", "glm", "ai", "r1", "v3", "v4", "k2"}


_PROVIDER_FAMILY = {"claude_cli": "claude", "anthropic": "claude", "gemini": "google", "gemini_cli": "google",
                    "codex_cli": "openai", "moonshot": "kimi", "zai": "glm", "dashscope": "qwen"}


def via(provider: str) -> str:
    """How a seat is reached: subscription (a CLI logged in with a plan), api
    (a direct key to one lab), aggregator (one key, many labs), local or mock."""
    if provider in CLI_BINS:
        return "subscription"
    if provider in AGGREGATORS:
        return "aggregator"
    if provider in LOCAL:
        return "local"
    return "mock" if provider == "mock" else "api"


def family(seat: Seat) -> str:
    if seat.provider in _PROVIDER_FAMILY:
        return _PROVIDER_FAMILY[seat.provider]
    if seat.provider == "cursor_cli":
        m = seat.model.lower()
        for k, f in _KEYWORDS:
            if k in m:
                return f
        return "cursor"
    if seat.provider in ("openai", "xai", "deepseek", "mistral", "perplexity"):
        return seat.provider
    m = seat.model.lower()
    if "/" in m and m.split("/")[0] in _PREFIX:
        return _PREFIX[m.split("/")[0]]
    for k, f in _KEYWORDS:
        if k in m:
            return f
    return "other"


def display_name(seat: Seat) -> str:
    """claude_cli:sonnet -> Claude Sonnet, openrouter:z-ai/glm-5.1 -> GLM-5.1,
    openrouter:nvidia/nemotron-3-super-120b-a12b -> Nemotron 3 Super 120b A12b."""
    if seat.provider == "claude_cli":
        return f"Claude {seat.model.title()}"
    default = seat.model.lower() in ("default", "auto", "")
    if seat.provider == "codex_cli" and default:
        return "ChatGPT (Codex)"
    if seat.provider == "gemini_cli" and default:
        return "Gemini CLI"
    if seat.provider == "cursor_cli" and default:
        return "Cursor Auto"
    base = seat.model.split("/")[-1].split(":")[0]
    if base.lower().startswith(("gpt-", "glm-")):
        head, _, rest = base.partition("-")
        return head.upper() + "-" + rest.replace("-", " ").title().replace(" ", " ")
    words = re.split(r"[-_ ]+", base)
    out = []
    for w in words:
        lw = w.lower()
        if lw in _UPPER or re.fullmatch(r"[vk]\d+(\.\d+)?|a?\d+b", lw):
            out.append(w.upper())
        elif lw == "deepseek":
            out.append("DeepSeek")
        else:
            out.append(w[:1].upper() + w[1:])
    name = " ".join(out)
    if seat.model.endswith(":free"):
        name += " (free)"
    return name


def _fast(latest: dict) -> list[str]:
    """Fast and cheap: the newest small model of four families, or the fixed list offline."""
    picks = [f"openrouter:{latest[f]['fast']['id']}" for f in ("deepseek", "glm", "openai", "google", "kimi", "qwen")
             if latest.get(f, {}).get("fast")]
    return (picks[:4] + ["claude_cli:haiku"]) if len(picks) >= 3 else FAST


def _problem(provider: str, signed_out: set[str]) -> str | None:
    if provider in signed_out:
        return "not signed in (see Connections)"
    return credential_problem(provider)


def live_name(raw: str) -> str:
    """OpenRouter names: Z.ai: GLM 5.2 -> GLM 5.2, DeepSeek: V4.1 -> DeepSeek V4.1."""
    if ": " not in raw:
        return raw
    lab, tail = raw.split(": ", 1)
    return f"{lab} {tail}" if re.match(r"^[vV]?\d", tail) else tail


def entry(seat: Seat, source: str = "", signed_out: set[str] | frozenset = frozenset(),
          live: dict | None = None) -> dict:
    """live: the OpenRouter row for this model, if known (date, price, context)."""
    problem = _problem(seat.provider, set(signed_out))
    fam = family(seat)
    name = display_name(seat)
    e = {"id": seat.id, "provider": seat.provider, "model": seat.model, "name": name,
         "family": fam, "via": via(seat.provider), "ready": problem is None, "reason": problem or "",
         "source": source, "created": 0, "price_in": None, "price_out": None, "context": 0, "new": False, "latest": ""}
    if live:
        e["name"] = live_name(live["name"]) or name
        e.update(created=live["created"], price_in=live["price_in"], price_out=live["price_out"],
                 context=live["context"], new=bool(live["created"]) and time.time() - live["created"] < live_models.NEW_DAYS * 86400)
    return e


def mixed(models: list[dict], limit: int = 8) -> list[str]:
    """Everything you have: one ready seat per model family, subscriptions
    first, so plans and API keys sit on the same council and argue."""
    rank = {"subscription": 0, "api": 1, "aggregator": 2, "local": 3, "mock": 4}
    picked, fams = [], set()
    for e in sorted(models, key=lambda e: (rank.get(e["via"], 5), e["source"] not in ("roster", "latest"),
                                           e.get("latest") != "flagship", -(e.get("created") or 0))):
        if e["ready"] and e["family"] not in fams:
            picked.append(e["id"])
            fams.add(e["family"])
    return picked[:limit]


def newest_preset(seen: dict[str, dict], signed_out: set[str]) -> dict:
    """The newest flagship of 8 (COUNCIL_LATEST_COUNT) different families via
    OpenRouter. A connected Claude plan takes the Claude seat for free."""
    seats = live_models.newest()
    claude_plan = credential_problem("claude_cli") is None and "claude_cli" not in signed_out
    if claude_plan:
        seats = ["claude_cli:sonnet" if family(parse_seats(sid)[0]) == "claude" else sid for sid in seats]
    chair = next((sid for sid in seats if sid.startswith("claude_cli:")), seats[0] if seats else "")
    return {"key": "newest", "seats": seats, "chair": chair}


_RANK = {"latest": 0, "roster": 1, "direct": 2, "curated": 3, "live": 4}


def catalog(signed_out: set[str] | None = None) -> dict:
    """signed_out: subscription providers whose CLI is installed but logged out.
    With a live OpenRouter list, every family shows its newest models first."""
    signed_out = signed_out or set()
    seen: dict[str, dict] = {}
    rows = live_models.cached_rows() or []
    by_id = {r["id"]: r for r in rows}
    latest = live_models.latest_by_family(rows) if rows else {}

    def add(seat: Seat, source: str, tag: str = "") -> None:
        live = by_id.get(seat.model) if seat.provider in ("openrouter", "aigateway") else None
        if seat.id not in seen:
            seen[seat.id] = entry(seat, source, signed_out, live)
        if tag and not seen[seat.id]["latest"]:
            seen[seat.id]["latest"] = tag

    rosters = {d: live_models.resolved_roster(resolve_roster(d)) for d in DOMAIN_KEYS}
    for d, r in rosters.items():
        for s in list(r.seats) + ([r.chair] if r.chair else []) + list(r.swarm_seats) + list(r.review_seats):
            add(s, "roster")
    for fam, info in latest.items():
        for tag in ("flagship", "fast"):
            if info[tag]:
                add(Seat("openrouter", info[tag]["id"]), "latest", tag)
        for r in info["all"][:6]:
            add(Seat("openrouter", r["id"]), "live")
    for sid in CURATED:
        seat = parse_seats(sid)[0]
        if rows and seat.provider == "openrouter" and seat.model not in by_id:
            continue  # gone from OpenRouter or renamed; the live list covers this family
        add(seat, "curated")
    for prov, model in DIRECT.items():
        if credential_problem(prov) is None:
            add(Seat(prov, model), "direct")
    order = {k: i for i, (k, _) in enumerate(FAMILIES)}
    labels = dict(FAMILIES)
    groups: dict[str, list[dict]] = {}
    for e in seen.values():
        groups.setdefault(e["family"], []).append(e)

    def sort_key(e: dict):
        return (not e["ready"], e["via"] != "subscription", _RANK.get(e["source"], 5),
                {"flagship": 0, "fast": 1}.get(e["latest"], 2), -(e["created"] or 0), e["name"])

    out_groups = []
    for f, ms in sorted(groups.items(), key=lambda kv: order.get(kv[0], 99)):
        flag = (latest.get(f) or {}).get("flagship")
        newest = {"name": seen[f"openrouter:{flag['id']}"]["name"], "created": flag["created"]} if flag else None
        out_groups.append({"family": f, "label": labels.get(f, f.title()), "newest": newest,
                           "models": sorted(ms, key=sort_key)})
    general = [s.id for s in rosters["general"].seats]
    ready_general = [sid for sid in general if seen[sid]["ready"]]
    presets = [
        {"key": "council", "seats": general, "chair": rosters["general"].chair.id if rosters["general"].chair else ""},
        {"key": "stock", "seats": [s.id for s in rosters["stock"].seats],
         "chair": rosters["stock"].chair.id if rosters["stock"].chair else ""},
        {"key": "fast", "seats": _fast(latest), "chair": ""},
    ]
    mine = mixed(list(seen.values()))
    if len(mine) >= 2:
        presets.insert(0, {"key": "mine", "seats": mine, "chair": mine[0]})
    if credential_problem("openrouter") is None:
        presets.insert(0, newest_preset(seen, signed_out))
    default = ready_general[:1] or [e["id"] for e in seen.values() if e["ready"]][:1] or general[:1]
    return {"groups": out_groups, "presets": presets, "default": default, "models": list(seen.values())}
