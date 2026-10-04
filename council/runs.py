"""Saved council runs. Every debate, swarm and deep run is written to runs/
with a small header, so Claude Code can list and re-read them later."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from . import config

HEADER_KEYS = ("date", "mode", "domain", "seats", "question")


def save_run(md: str, key: str, mode: str, question: str, seats: str = "") -> Path | None:
    try:
        config.RUNS_DIR.mkdir(exist_ok=True)
        slug = re.sub(r"[^\w]+", "-", question, flags=re.U).strip("-")[:40] or "run"
        now = datetime.now()
        path = config.RUNS_DIR / f"{now:%Y%m%d-%H%M%S}_{mode}_{key}_{slug}.md"
        n = 1
        while path.exists():
            n += 1
            path = config.RUNS_DIR / f"{now:%Y%m%d-%H%M%S}_{mode}_{key}_{slug}_{n}.md"
        first = next((ln for ln in question.splitlines() if ln.strip()), question)
        q = " ".join(first.split())[:300]
        head = "\n".join([
            "---",
            f"date: {now:%Y-%m-%d %H:%M:%S}",
            f"mode: {mode}",
            f"domain: {key}",
            f"seats: {seats}",
            f"question: {q}",
            "---",
            "",
        ])
        path.write_text(head + md, encoding="utf-8")
        return path
    except OSError:
        return None


def _header(text: str) -> dict:
    out: dict = {}
    if not text.startswith("---\n"):
        return out
    end = text.find("\n---", 4)
    for line in text[4:end].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            if k.strip() in HEADER_KEYS:
                out[k.strip()] = v.strip()
    return out


def list_runs(n: int = 20) -> list[dict]:
    if not config.RUNS_DIR.exists():
        return []
    files = sorted(config.RUNS_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[: max(1, n)]
    rows = []
    for f in files:
        try:
            with f.open(encoding="utf-8") as fh:
                head = fh.read(1500)
        except OSError:
            continue
        h = _header(head)
        if not h:  # v1 files: 20250101-120000_domain_slug.md
            parts = f.stem.split("_", 2)
            h = {"date": parts[0], "mode": "debate or swarm", "domain": parts[1] if len(parts) > 1 else "",
                 "question": parts[2].replace("-", " ") if len(parts) > 2 else ""}
        h["name"] = f.name
        h["kb"] = f"{f.stat().st_size / 1024:.0f}"
        rows.append(h)
    return rows


def _resolve(name: str) -> Path:
    path = (config.RUNS_DIR / Path(name).name).resolve()
    if path.parent != config.RUNS_DIR.resolve() or path.suffix != ".md":
        raise ValueError("run names are plain file names inside runs/")
    if not path.exists():
        raise FileNotFoundError(f"no run named {Path(name).name}; use council_runs to list them")
    return path


def sections(text: str) -> list[str]:
    return [m.group(1).strip() for m in re.finditer(r"^## (.+)$", text, re.M)]


def read_run(name: str, section: str = "", max_chars: int = 20000) -> str:
    """Whole run (truncated) or one ## section, matched by a prefix of its title."""
    text = _resolve(name).read_text(encoding="utf-8")
    if section:
        want = section.strip().lower()
        chunks = re.split(r"(?m)^(?=## )", text)
        for c in chunks:
            title = c.splitlines()[0][3:].strip().lower() if c.startswith("## ") else ""
            if title.startswith(want) or (want and want in title):
                return c[:max_chars] + ("\n[section truncated]" if len(c) > max_chars else "")
        return f"No section starting with '{section}'. Sections: " + "; ".join(sections(text))
    if len(text) > max_chars:
        return text[:max_chars] + "\n[run truncated; sections: " + "; ".join(sections(text)) + "]"
    return text
