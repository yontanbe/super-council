"""Chat conversations for the web chat page. One JSON file per conversation
in chats/ (gitignored, readable only by the owner, like .env)."""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path

from . import config

_ID = re.compile(r"^[a-f0-9]{12}$")


def _dir() -> Path:
    d = config.CHATS_DIR
    d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    return d


def _path(cid: str) -> Path:
    if not _ID.match(cid or ""):
        raise ValueError("bad conversation id")
    return _dir() / f"{cid}.json"


def new(models: list[str] | None = None, title: str = "") -> dict:
    now = time.time()
    conv = {"id": uuid.uuid4().hex[:12], "title": title, "created": now, "updated": now,
            "models": list(models or []), "messages": []}
    save(conv)
    return conv


def load(cid: str) -> dict:
    path = _path(cid)
    if not path.exists():
        raise FileNotFoundError("no such conversation")
    return json.loads(path.read_text(encoding="utf-8"))


def save(conv: dict) -> None:
    path = _path(conv["id"])
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(conv, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)


def delete(cid: str) -> bool:
    path = _path(cid)
    if path.exists():
        path.unlink()
        return True
    return False


def auto_title(text: str) -> str:
    first = next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "New chat")
    first = re.sub(r"\s+", " ", first)
    return first[:60] + ("…" if len(first) > 60 else "")


def add_message(cid: str, msg: dict) -> dict:
    conv = load(cid)
    msg = {"id": uuid.uuid4().hex[:10], "ts": time.time(), **msg}
    conv["messages"].append(msg)
    if not conv.get("title") and msg.get("role") == "user":
        conv["title"] = auto_title(msg.get("content", ""))
    conv["updated"] = time.time()
    save(conv)
    return msg


def update_message(cid: str, mid: str, **fields) -> None:
    conv = load(cid)
    for m in conv["messages"]:
        if m.get("id") == mid:
            m.update(fields)
            break
    conv["updated"] = time.time()
    save(conv)


def list_all() -> list[dict]:
    out = []
    for f in _dir().glob("*.json"):
        try:
            c = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        out.append({"id": c["id"], "title": c.get("title") or "New chat", "updated": c.get("updated", 0),
                    "models": c.get("models", []), "count": len(c.get("messages", []))})
    return sorted(out, key=lambda c: -c["updated"])


def history(conv: dict, upto: int | None = None, max_messages: int = 20, max_chars: int = 24000) -> list[dict]:
    """Earlier messages as chat turns for a model: user and assistant, newest
    kept first when trimming. Council verdicts count as assistant turns."""
    msgs = conv.get("messages", [])[: upto if upto is not None else None]
    turns = []
    for m in msgs:
        text = (m.get("content") or "").strip()
        if not text or m.get("status") == "error":
            continue
        if m.get("role") == "user":
            turns.append({"role": "user", "content": text})
        else:
            prefix = "(Council verdict) " if m.get("kind") == "council" else ""
            turns.append({"role": "assistant", "content": prefix + text})
    turns = turns[-max_messages:]
    total, kept = 0, []
    for t in reversed(turns):
        total += len(t["content"])
        if total > max_chars and kept:
            break
        kept.append(t)
    kept.reverse()
    while kept and kept[0]["role"] != "user":  # chat APIs want to start with the user
        kept.pop(0)
    return kept


def context_block(conv: dict, upto: int | None = None, per_msg: int = 600, last: int = 6) -> str:
    """A short summary of the earlier conversation for a council question."""
    turns = history(conv, upto)[-last:]
    if not turns:
        return ""
    lines = [f"{'User' if t['role'] == 'user' else 'Assistant'}: {' '.join(t['content'].split())[:per_msg]}" for t in turns]
    return "EARLIER IN THIS CONVERSATION (context only):\n" + "\n".join(lines)
