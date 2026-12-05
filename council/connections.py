"""Subscription connections: the official CLIs of each lab, logged in with the
user's own plan (Claude, ChatGPT through Codex, Gemini, Cursor).

The council never reads or stores their tokens. It only asks each CLI whether
it is logged in, and can start the CLI's own login flow so the user finishes it
in the browser. Output from those commands is reduced to a few fields (logged
in, method, account) and passed through redact() before it leaves this module.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import time
from pathlib import Path

from .config import env
from .providers import CLI_LABEL, cli_bin, cli_env, redact

CONNECTIONS = {
    "claude": {
        "provider": "claude_cli", "name": "Claude", "plan": "Claude Pro or Max",
        "install": "npm install -g @anthropic-ai/claude-code",
        "login": "claude auth login", "login_args": ["auth", "login", "--claudeai"],
        "models": ["sonnet", "opus", "haiku"],
    },
    "codex": {
        "provider": "codex_cli", "name": "ChatGPT (Codex)", "plan": "ChatGPT Plus, Pro, Business or Enterprise",
        "install": "npm install -g @openai/codex",
        "login": "codex login", "login_args": ["login"],
        "models": ["default"],
    },
    "gemini": {
        "provider": "gemini_cli", "name": "Gemini", "plan": "Google account (free tier) or Google AI Pro or Ultra",
        "install": "npm install -g @google/gemini-cli",
        "login": "gemini", "login_args": None,
        "models": ["default", "gemini-2.5-pro", "gemini-2.5-flash"],
    },
    "cursor": {
        "provider": "cursor_cli", "name": "Cursor", "plan": "Cursor Pro, Pro+ or Ultra",
        "install": "curl https://cursor.com/install -fsS | bash",
        "login": "cursor-agent login", "login_args": ["login"],
        "models": ["auto"],
    },
}
BY_PROVIDER = {c["provider"]: k for k, c in CONNECTIONS.items()}

# API keys: direct keys to one lab, and gateways where one key reaches many.
# (provider, display name, env var, where to get a key, kind)
API_KEYS = [
    ("openrouter", "OpenRouter", "OPENROUTER_API_KEY", "https://openrouter.ai/keys", "aggregator"),
    ("aigateway", "Vercel AI Gateway", "AI_GATEWAY_API_KEY", "https://vercel.com/ai-gateway", "aggregator"),
    ("together", "Together AI", "TOGETHER_API_KEY", "https://api.together.ai/settings/api-keys", "aggregator"),
    ("hf", "Hugging Face", "HF_TOKEN", "https://huggingface.co/settings/tokens", "aggregator"),
    ("openai", "OpenAI", "OPENAI_API_KEY", "https://platform.openai.com/api-keys", "api"),
    ("anthropic", "Anthropic", "ANTHROPIC_API_KEY", "https://console.anthropic.com/settings/keys", "api"),
    ("gemini", "Google Gemini", "GEMINI_API_KEY", "https://aistudio.google.com/apikey", "api"),
    ("deepseek", "DeepSeek", "DEEPSEEK_API_KEY", "https://platform.deepseek.com/api_keys", "api"),
    ("moonshot", "Moonshot (Kimi)", "MOONSHOT_API_KEY", "https://platform.moonshot.ai/console/api-keys", "api"),
    ("zai", "Z.ai (GLM)", "ZAI_API_KEY", "https://z.ai/manage-apikey/apikey-list", "api"),
    ("dashscope", "Alibaba Qwen", "DASHSCOPE_API_KEY", "https://modelstudio.console.alibabacloud.com", "api"),
    ("nvidia", "NVIDIA (Nemotron)", "NVIDIA_API_KEY", "https://build.nvidia.com", "api"),
    ("xai", "xAI (Grok)", "XAI_API_KEY", "https://console.x.ai", "api"),
    ("mistral", "Mistral", "MISTRAL_API_KEY", "https://console.mistral.ai/api-keys", "api"),
    ("groq", "Groq", "GROQ_API_KEY", "https://console.groq.com/keys", "api"),
    ("perplexity", "Perplexity", "PERPLEXITY_API_KEY", "https://www.perplexity.ai/account/api", "api"),
]


def api_keys() -> list[dict]:
    """Which API keys are set. Never the values."""
    from .providers import compat_info
    rows = []
    for prov, name, var, url, kind in API_KEYS:
        if prov != "anthropic":
            var = compat_info(prov)[1] or var
        rows.append({"provider": prov, "name": name, "key": var, "set": bool(env(var)), "url": url, "kind": kind})
    return rows

_cache: dict[str, tuple[float, dict]] = {}
_logins: dict[str, dict] = {}
CACHE_SECONDS = 60
URL_RE = re.compile(r"https://[^\s\"'<>)\]]+")
CODE_RE = re.compile(r"\b([A-Z0-9]{4}-[A-Z0-9]{4,5})\b")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


async def _run(argv: list[str], provider: str, timeout: float = 20) -> tuple[int, str]:
    try:
        proc = await asyncio.create_subprocess_exec(
            *argv, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT, env=cli_env(provider))
    except OSError as e:
        return 127, str(e)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        return 124, "timed out"
    return proc.returncode or 0, out.decode(errors="replace")


def _gemini_dir() -> Path:
    return Path(env("GEMINI_CLI_HOME") or Path.home()) / ".gemini"


async def _probe(key: str) -> dict:
    """Ask one CLI if it is logged in. Returns logged_in True, False or None
    (unknown), a method and maybe an account email. Never raw output."""
    c = CONNECTIONS[key]
    exe = cli_bin(c["provider"])
    if not exe:
        return {"installed": False, "logged_in": False, "method": "", "account": "", "detail": ""}
    out: dict = {"installed": True, "logged_in": None, "method": "", "account": "", "detail": ""}
    if key == "claude":
        code, text = await _run([exe, "auth", "status", "--json"], c["provider"])
        try:
            data = json.loads(text[text.index("{"):])
        except ValueError:
            data = {}
        out["logged_in"] = bool(data.get("loggedIn")) if data else (False if code else None)
        out["method"] = str(data.get("authMethod") or "")
        acct = data.get("account") if isinstance(data.get("account"), dict) else {}
        out["account"] = str(data.get("email") or acct.get("email") or "")
        if out["method"] in ("api_key", "apiKey"):
            out["detail"] = "logged in with an API key, not a subscription"
    elif key == "codex":
        code, text = await _run([exe, "login", "status"], c["provider"])
        low = text.lower()
        if "not logged in" in low:
            out["logged_in"] = False
        elif "logged in" in low:
            out["logged_in"] = True
            out["method"] = "chatgpt" if "chatgpt" in low else "other"
            if out["method"] != "chatgpt":
                out["detail"] = "logged in without ChatGPT, usage bills to that account"
        else:
            out["logged_in"] = None if code == 0 else False
    elif key == "gemini":
        d = _gemini_dir()
        creds = d / "oauth_creds.json"
        method = ""
        try:
            settings = json.loads((d / "settings.json").read_text(encoding="utf-8"))
            sec = settings.get("security", {}) if isinstance(settings.get("security"), dict) else {}
            method = str((sec.get("auth") or {}).get("selectedType") or settings.get("selectedAuthType") or "")
        except (OSError, ValueError, AttributeError):
            pass
        out["method"] = method or ("oauth-personal" if creds.exists() else "")
        out["logged_in"] = creds.exists()
        try:
            acc = json.loads((d / "google_accounts.json").read_text(encoding="utf-8"))
            out["account"] = str(acc.get("active") or "")
        except (OSError, ValueError, AttributeError):
            pass
        if method and method not in ("oauth-personal", "cloud-shell"):
            out["detail"] = "Gemini CLI is set to an API key; choose Login with Google in gemini"
    elif key == "cursor":
        code, text = await _run([exe, "status"], c["provider"])
        low = text.lower()
        if "not logged in" in low or "not authenticated" in low or "unauthenticated" in low:
            out["logged_in"] = False
        elif "logged in" in low or "authenticated" in low:
            out["logged_in"] = True
        else:
            out["logged_in"] = None if code == 0 else False
        m = EMAIL_RE.search(text)
        if m and out["logged_in"]:
            out["account"] = m.group(0)
    out["account"] = out["account"] if EMAIL_RE.fullmatch(out["account"] or "") else ""
    out["detail"] = redact(out["detail"])
    return out


def _login_view(key: str) -> dict | None:
    lg = _logins.get(key)
    if not lg:
        return None
    return {"state": lg["state"], "url": lg["url"], "code": lg["code"], "needs_code": lg["needs_code"],
            "message": lg["message"], "started": lg["started"]}


def describe(key: str, probe: dict) -> dict:
    c = CONNECTIONS[key]
    status = ("missing" if not probe["installed"] else "connected" if probe["logged_in"]
              else "unknown" if probe["logged_in"] is None else "signed_out")
    return {
        "key": key, "provider": c["provider"], "name": c["name"], "cli": CLI_LABEL[c["provider"]],
        "plan": c["plan"], "install": c["install"], "login": c["login"],
        "can_login_here": c["login_args"] is not None,
        "status": status, **probe, "models": c["models"], "login_flow": _login_view(key),
    }


async def status(key: str, fresh: bool = False) -> dict:
    hit = _cache.get(key)
    if hit and not fresh and time.time() - hit[0] < CACHE_SECONDS:
        return describe(key, hit[1])
    probe = await _probe(key)
    _cache[key] = (time.time(), probe)
    return describe(key, probe)


async def all_status(fresh: bool = False) -> list[dict]:
    return list(await asyncio.gather(*(status(k, fresh) for k in CONNECTIONS)))


def connected_providers() -> set[str]:
    """Subscription providers whose last known state is logged in (cache only,
    no subprocess). Unknown counts as usable when the CLI is installed."""
    ok = set()
    for key, c in CONNECTIONS.items():
        hit = _cache.get(key)
        if hit and hit[1]["installed"] and hit[1]["logged_in"] is not False:
            ok.add(c["provider"])
    return ok


def summary_lines(subs: list[dict]) -> list[str]:
    """Plain text lines for council_status and the command line."""
    words = {"connected": "connected", "signed_out": "installed, not signed in", "missing": "not installed",
             "unknown": "installed, login state unknown"}
    lines = []
    for c in subs:
        line = f"  - {c['name']} ({c['provider']}): {words[c['status']]}"
        if c["account"]:
            line += f" as {c['account']}"
        if c["detail"]:
            line += f", {c['detail']}"
        if c["status"] == "missing":
            line += f". Install: {c['install']}"
        elif c["status"] != "connected":
            line += f". Sign in: {c['login']}"
        lines.append(line)
    keys = api_keys()
    have = [r["name"] for r in keys if r["set"]]
    lines.append("  - API keys set: " + (", ".join(have) if have else "none"))
    return lines


# ------------------------------------------------------------------ login flow

async def _pump(key: str, proc) -> None:
    lg = _logins[key]
    try:
        while True:
            line = await asyncio.wait_for(proc.stdout.readline(), max(1, lg["deadline"] - time.time()))
            if not line:
                break
            text = line.decode(errors="replace").strip()
            if not lg["url"]:
                m = URL_RE.search(text)
                if m:
                    lg["url"] = m.group(0).rstrip(".,")
            if not lg["code"]:
                m = CODE_RE.search(text)
                if m:
                    lg["code"] = m.group(1)
            if re.search(r"paste|enter (the )?code|authorization code", text, re.I):
                lg["needs_code"] = True
        await proc.wait()
        lg["state"] = "done" if proc.returncode == 0 else "failed"
        lg["message"] = "" if proc.returncode == 0 else f"login exited with code {proc.returncode}"
    except (asyncio.TimeoutError, asyncio.CancelledError):
        lg["state"] = "expired"
        lg["message"] = "login window closed, start again"
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    finally:
        _cache.pop(key, None)


async def start_login(key: str) -> dict:
    """Start the CLI's own login. The CLI opens the browser on this machine
    when it can; the page also shows the URL and device code it printed."""
    c = CONNECTIONS[key]
    if c["login_args"] is None:
        return {"state": "terminal", "message": f"run {c['login']} in a terminal and choose Login with Google"}
    exe = cli_bin(c["provider"])
    if not exe:
        return {"state": "failed", "message": f"install first: {c['install']}"}
    old = _logins.get(key)
    if old and old["state"] == "running":
        return _login_view(key)
    child = cli_env(c["provider"])
    child.pop("COUNCIL_NESTED", None)
    if key == "cursor" and env("COUNCIL_LOGIN_NO_BROWSER"):
        child["NO_OPEN_BROWSER"] = "1"
    proc = await asyncio.create_subprocess_exec(
        exe, *c["login_args"], stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT, env=child)
    _logins[key] = {"state": "running", "url": "", "code": "", "needs_code": False, "message": "",
                    "started": time.time(), "deadline": time.time() + 600, "proc": proc}
    _logins[key]["task"] = asyncio.create_task(_pump(key, proc))
    for _ in range(40):  # wait up to 8 seconds for a URL or an exit
        lg = _logins[key]
        if lg["url"] or lg["state"] != "running":
            break
        await asyncio.sleep(0.2)
    return _login_view(key)


async def send_code(key: str, code: str) -> dict:
    """Pass the code the browser shows back to a login that asks for it."""
    lg = _logins.get(key)
    code = re.sub(r"\s+", "", str(code))[:400]
    if not lg or lg["state"] != "running" or not code:
        return {"ok": False, "error": "no login waiting for a code"}
    proc = lg["proc"]
    proc.stdin.write((code + "\n").encode())
    await proc.stdin.drain()
    return {"ok": True}


async def cancel_login(key: str) -> None:
    lg = _logins.get(key)
    if lg and lg["state"] == "running" and lg["proc"].returncode is None:
        lg["proc"].kill()
