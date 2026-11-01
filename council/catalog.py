"""The model catalog behind the chat page's model picker: every seat from
the rosters plus a curated list, grouped by model family, with a readable
name and whether the key for it is set."""
from __future__ import annotations

import re

from .config import DOMAIN_KEYS, Seat, parse_seats, resolve_roster
from .providers import credential_problem

CURATED = [
    "claude_cli:opus", "claude_cli:sonnet", "claude_cli:haiku",
    "openrouter:openai/gpt-5.5", "openrouter:openai/gpt-5-mini",
    "openrouter:moonshotai/kimi-k2.6", "openrouter:moonshotai/kimi-k2-thinking",
    "openrouter:z-ai/glm-5.1", "openrouter:z-ai/glm-5.3", "openrouter:z-ai/glm-4.7-flash",
    "openrouter:deepseek/deepseek-v4-pro", "openrouter:deepseek/deepseek-v4-flash", "openrouter:deepseek/deepseek-r1",
    "openrouter:nvidia/nemotron-3-super-120b-a12b", "openrouter:nvidia/nemotron-3-ultra-550b-a55b",
    "openrouter:google/gemini-2.5-pro", "openrouter:qwen/qwen3-235b-a22b", "openrouter:x-ai/grok-4",
    "perplexity:sonar-pro", "gemini:gemini-2.5-pro", "ollama:llama3.1",
]
FAST = ["openrouter:deepseek/deepseek-v4-flash", "openrouter:z-ai/glm-4.7-flash", "openrouter:openai/gpt-5-mini",
        "claude_cli:haiku"]

FAMILIES = [  # key, label, order
    ("claude", "Claude"), ("openai", "OpenAI"), ("kimi", "Kimi"), ("glm", "GLM"), ("deepseek", "DeepSeek"),
    ("nvidia", "Nemotron"), ("google", "Gemini"), ("qwen", "Qwen"), ("xai", "Grok"), ("meta", "Llama"),
    ("mistral", "Mistral"), ("perplexity", "Perplexity"), ("other", "Other"),
]
_PREFIX = {"openai": "openai", "moonshotai": "kimi", "z-ai": "glm", "zai": "glm", "thudm": "glm", "deepseek": "deepseek",
           "deepseek-ai": "deepseek", "nvidia": "nvidia", "google": "google", "qwen": "qwen", "x-ai": "xai",
           "meta-llama": "meta", "mistralai": "mistral", "perplexity": "perplexity", "anthropic": "claude"}
_KEYWORDS = [("kimi", "kimi"), ("glm", "glm"), ("nemotron", "nvidia"), ("deepseek", "deepseek"), ("qwen", "qwen"),
             ("llama", "meta"), ("gemma", "google"), ("gemini", "google"), ("gpt", "openai"), ("mistral", "mistral"),
             ("grok", "xai"), ("sonar", "perplexity"), ("claude", "claude")]
_UPPER = {"gpt", "glm", "ai", "r1", "v3", "v4", "k2"}


def family(seat: Seat) -> str:
    if seat.provider in ("claude_cli", "anthropic"):
        return "claude"
    if seat.provider == "gemini":
        return "google"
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


def entry(seat: Seat, source: str = "") -> dict:
    problem = credential_problem(seat.provider)
    fam = family(seat)
    return {"id": seat.id, "provider": seat.provider, "model": seat.model, "name": display_name(seat),
            "family": fam, "ready": problem is None, "reason": problem or "", "source": source}


def catalog() -> dict:
    seen: dict[str, dict] = {}

    def add(seat: Seat, source: str) -> None:
        if seat.id not in seen:
            seen[seat.id] = entry(seat, source)

    rosters = {d: resolve_roster(d) for d in DOMAIN_KEYS}
    for d, r in rosters.items():
        for s in list(r.seats) + ([r.chair] if r.chair else []) + list(r.swarm_seats) + list(r.review_seats):
            add(s, "roster")
    for sid in CURATED:
        add(parse_seats(sid)[0], "curated")
    order = {k: i for i, (k, _) in enumerate(FAMILIES)}
    labels = dict(FAMILIES)
    groups: dict[str, list[dict]] = {}
    for e in seen.values():
        groups.setdefault(e["family"], []).append(e)
    out_groups = [{"family": f, "label": labels.get(f, f.title()),
                   "models": sorted(ms, key=lambda e: (not e["ready"], e["source"] != "roster", e["name"]))}
                  for f, ms in sorted(groups.items(), key=lambda kv: order.get(kv[0], 99))]
    general = [s.id for s in rosters["general"].seats]
    ready_general = [sid for sid in general if seen[sid]["ready"]]
    presets = [
        {"key": "council", "seats": general, "chair": rosters["general"].chair.id if rosters["general"].chair else ""},
        {"key": "stock", "seats": [s.id for s in rosters["stock"].seats],
         "chair": rosters["stock"].chair.id if rosters["stock"].chair else ""},
        {"key": "fast", "seats": FAST, "chair": ""},
    ]
    default = ready_general[:1] or [e["id"] for e in seen.values() if e["ready"]][:1] or general[:1]
    return {"groups": out_groups, "presets": presets, "default": default, "models": list(seen.values())}
